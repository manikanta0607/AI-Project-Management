from dataclasses import dataclass
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_token
from app.database.session import get_db
from app.models.identity import Permission, Role, RolePermission, User, UserRole
from app.models.organization import Organization


security = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthContext:
    user: User
    organization: Organization


async def get_auth_context(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> AuthContext:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")

    try:
        payload = decode_token(credentials.credentials, "access")
        user_id = UUID(payload["sub"])
        organization_id = UUID(payload["organization_id"])
    except (ValueError, KeyError) as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token") from exc

    user = await db.scalar(
        select(User).where(
            User.id == user_id,
            User.organization_id == organization_id,
            User.deleted_at.is_(None),
            User.is_active.is_(True),
        )
    )
    organization = await db.scalar(
        select(Organization).where(
            Organization.id == organization_id,
            Organization.deleted_at.is_(None),
        )
    )
    if user is None or organization is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account or organization unavailable")

    return AuthContext(user=user, organization=organization)


def require_organization(
    organization_id: UUID,
    auth: AuthContext = Depends(get_auth_context),
) -> AuthContext:
    if auth.organization.id != organization_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cross-tenant access denied")
    return auth


async def require_roles(
    required_roles: set[str],
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> AuthContext:
    if auth.user.is_super_admin:
        return auth

    codes = (
        await db.scalars(
            select(Role.code)
            .join(UserRole, UserRole.role_id == Role.id)
            .where(
                UserRole.user_id == auth.user.id,
                Role.organization_id == auth.organization.id,
                Role.deleted_at.is_(None),
            )
        )
    ).all()
    if required_roles.isdisjoint(set(codes)):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Required role missing")
    return auth


async def require_manager_context(
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> AuthContext:
    return await require_roles({"company_admin", "manager"}, auth, db)


async def require_permissions(
    required_permissions: set[str],
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> AuthContext:
    if auth.user.is_super_admin:
        return auth

    codes = (
        await db.scalars(
            select(Permission.code)
            .join(RolePermission, RolePermission.permission_id == Permission.id)
            .join(Role, Role.id == RolePermission.role_id)
            .join(UserRole, UserRole.role_id == Role.id)
            .where(
                UserRole.user_id == auth.user.id,
                Role.organization_id == auth.organization.id,
                Permission.deleted_at.is_(None),
                Role.deleted_at.is_(None),
            )
        )
    ).all()
    if required_permissions.isdisjoint(set(codes)):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Required permission missing")
    return auth
