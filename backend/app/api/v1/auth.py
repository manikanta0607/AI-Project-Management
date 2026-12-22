import hashlib
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import AuthContext, get_auth_context
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.database.session import get_db
from app.models.identity import Role, User, UserRole
from app.models.organization import Organization, OrganizationSettings
from app.models.workforce import Employee, EmployeeInvitation
from app.schemas.auth import (
    CurrentUserResponse,
    EmployeeInviteAccept,
    LoginRequest,
    OrganizationRegistration,
    RefreshRequest,
    TokenResponse,
)


router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register_organization(
    request: OrganizationRegistration,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    existing = await db.scalar(
        select(Organization).where(
            Organization.slug == request.organization_slug,
            Organization.deleted_at.is_(None),
        )
    )
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Organization slug is already in use")

    organization = Organization(
        name=request.organization_name,
        slug=request.organization_slug,
        status="pending",
        billing_email=str(request.billing_email) if request.billing_email else None,
        is_verified=False,
    )
    db.add(organization)
    await db.flush()

    db.add(OrganizationSettings(organization_id=organization.id))

    admin_role = Role(
        organization_id=organization.id,
        code="company_admin",
        name="Company Administrator",
        is_system=True,
    )
    db.add(admin_role)
    await db.flush()

    admin = User(
        organization_id=organization.id,
        email=str(request.admin_email).lower(),
        full_name=request.admin_full_name,
        hashed_password=hash_password(request.password),
        is_active=True,
        email_verified=False,
        is_super_admin=False,
    )
    db.add(admin)
    await db.flush()
    db.add(UserRole(user_id=admin.id, role_id=admin_role.id))
    await db.commit()
    await db.refresh(admin)

    return TokenResponse(
        access_token=create_access_token(admin.id, organization.id),
        refresh_token=create_refresh_token(admin.id, organization.id),
    )


@router.post("/login", response_model=TokenResponse)
async def login(request: LoginRequest, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    organization = await db.scalar(
        select(Organization).where(
            Organization.slug == request.organization_slug,
            Organization.deleted_at.is_(None),
        )
    )
    if organization is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    user = await db.scalar(
        select(User).where(
            User.organization_id == organization.id,
            User.email == str(request.email).lower(),
            User.deleted_at.is_(None),
        )
    )
    if user is None or not user.is_active or not verify_password(request.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    return TokenResponse(
        access_token=create_access_token(user.id, organization.id),
        refresh_token=create_refresh_token(user.id, organization.id),
    )


@router.post("/employee-invites/accept", response_model=TokenResponse)
async def accept_employee_invite(
    request: EmployeeInviteAccept,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    token_hash = hashlib.sha256(request.token.encode("utf-8")).hexdigest()
    invitation = await db.scalar(
        select(EmployeeInvitation).where(
            EmployeeInvitation.token_hash == token_hash,
            EmployeeInvitation.accepted_at.is_(None),
            EmployeeInvitation.revoked_at.is_(None),
            EmployeeInvitation.deleted_at.is_(None),
        )
    )
    now = datetime.now(timezone.utc)
    if invitation is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invitation is invalid, expired, revoked, or already accepted",
        )
    expires_at = invitation.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invitation is invalid, expired, revoked, or already accepted",
        )

    employee = await db.scalar(
        select(Employee).where(
            Employee.id == invitation.employee_id,
            Employee.organization_id == invitation.organization_id,
            Employee.deleted_at.is_(None),
        )
    )
    if employee is None or employee.user_id is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Employee profile is unavailable or already linked to an account",
        )

    existing_user = await db.scalar(
        select(User).where(
            User.organization_id == invitation.organization_id,
            User.email == employee.email.lower(),
            User.deleted_at.is_(None),
        )
    )
    if existing_user is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account already exists for this employee email",
        )

    employee_role = await db.scalar(
        select(Role).where(
            Role.organization_id == invitation.organization_id,
            Role.code == "employee",
            Role.deleted_at.is_(None),
        )
    )
    if employee_role is None:
        employee_role = Role(
            organization_id=invitation.organization_id,
            code="employee",
            name="Employee",
            is_system=True,
        )
        db.add(employee_role)
        await db.flush()

    user = User(
        organization_id=invitation.organization_id,
        email=employee.email.lower(),
        full_name=employee.full_name,
        hashed_password=hash_password(request.password),
        is_active=True,
        email_verified=False,
        is_super_admin=False,
    )
    db.add(user)
    try:
        await db.flush()
        employee.user_id = user.id
        invitation.accepted_at = now
        db.add(UserRole(user_id=user.id, role_id=employee_role.id))
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This invitation was already used or an account already exists for this email",
        ) from exc

    return TokenResponse(
        access_token=create_access_token(user.id, invitation.organization_id),
        refresh_token=create_refresh_token(user.id, invitation.organization_id),
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh(request: RefreshRequest, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    try:
        payload = decode_token(request.refresh_token, "refresh")
        user_id = payload["sub"]
        organization_id = payload["organization_id"]
    except (ValueError, KeyError) as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired refresh token") from exc

    user = await db.scalar(
        select(User).where(
            User.id == user_id,
            User.organization_id == organization_id,
            User.deleted_at.is_(None),
            User.is_active.is_(True),
        )
    )
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account unavailable")

    return TokenResponse(
        access_token=create_access_token(user.id, user.organization_id),
        refresh_token=create_refresh_token(user.id, user.organization_id),
    )


@router.get("/me", response_model=CurrentUserResponse)
async def get_current_user(auth: AuthContext = Depends(get_auth_context)) -> CurrentUserResponse:
    return CurrentUserResponse(
        id=auth.user.id,
        organization_id=auth.organization.id,
        email=auth.user.email,
        full_name=auth.user.full_name,
        is_super_admin=auth.user.is_super_admin,
    )
