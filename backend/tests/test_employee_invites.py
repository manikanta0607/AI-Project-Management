from datetime import datetime, timedelta, timezone
import hashlib

import pytest
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.v1.auth import accept_employee_invite
from app.api.v1.employee import get_my_employee_profile
from app.api.v1.management import create_employee_invite
from app.core.dependencies import AuthContext, require_manager_context
from app.models.base import Base
from app.models.identity import Role, User, UserRole
from app.models.organization import Organization
from app.models.workforce import Employee, EmployeeInvitation
from app.schemas.auth import EmployeeInviteAccept


@pytest.mark.asyncio
async def test_employee_invite_creates_linked_account_and_is_one_time() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with Session() as session:
        organization = Organization(name="Example Co", slug="example-co", status="active")
        session.add(organization)
        await session.flush()
        manager_role = Role(
            organization_id=organization.id,
            code="company_admin",
            name="Company Administrator",
            is_system=True,
        )
        manager = User(
            organization_id=organization.id,
            email="manager@example.com",
            full_name="Manager",
            hashed_password="not-used",
        )
        employee = Employee(
            organization_id=organization.id,
            employee_code="EMP-1",
            full_name="New Employee",
            email="new.employee@example.com",
        )
        session.add_all([manager_role, manager, employee])
        await session.flush()
        session.add(UserRole(user_id=manager.id, role_id=manager_role.id))
        await session.commit()

        manager_auth = AuthContext(user=manager, organization=organization)
        first_invite = await create_employee_invite(employee.id, manager_auth, session)
        second_invite = await create_employee_invite(employee.id, manager_auth, session)

        with pytest.raises(HTTPException) as revoked:
            await accept_employee_invite(
                EmployeeInviteAccept(token=first_invite.token, password="A-secure-employee-password"),
                session,
            )
        assert revoked.value.status_code == 400

        tokens = await accept_employee_invite(
            EmployeeInviteAccept(token=second_invite.token, password="A-secure-employee-password"),
            session,
        )
        assert tokens.access_token
        assert tokens.refresh_token

        user = await session.scalar(
            select(User).where(
                User.organization_id == organization.id,
                User.email == employee.email,
            )
        )
        assert user is not None
        assert employee.user_id == user.id
        profile = await get_my_employee_profile(AuthContext(user=user, organization=organization), session)
        assert profile.employee_code == employee.employee_code

        employee_auth = AuthContext(user=user, organization=organization)
        with pytest.raises(HTTPException) as role_error:
            await require_manager_context(employee_auth, session)
        assert role_error.value.status_code == 403

        with pytest.raises(HTTPException) as reused:
            await accept_employee_invite(
                EmployeeInviteAccept(token=second_invite.token, password="A-secure-employee-password"),
                session,
            )
        assert reused.value.status_code == 400

    await engine.dispose()


@pytest.mark.asyncio
async def test_employee_invite_rejects_expired_tokens_and_foreign_employee_ids() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with Session() as session:
        organization = Organization(name="Example Co", slug="example-co", status="active")
        foreign_organization = Organization(name="Other Co", slug="other-co", status="active")
        session.add_all([organization, foreign_organization])
        await session.flush()
        manager_role = Role(
            organization_id=organization.id,
            code="company_admin",
            name="Company Administrator",
            is_system=True,
        )
        manager = User(
            organization_id=organization.id,
            email="manager@example.com",
            full_name="Manager",
            hashed_password="not-used",
        )
        employee = Employee(
            organization_id=organization.id,
            employee_code="EMP-1",
            full_name="New Employee",
            email="new.employee@example.com",
        )
        foreign_employee = Employee(
            organization_id=foreign_organization.id,
            employee_code="EMP-2",
            full_name="Foreign Employee",
            email="foreign.employee@example.com",
        )
        session.add_all([manager_role, manager, employee, foreign_employee])
        await session.flush()
        session.add(UserRole(user_id=manager.id, role_id=manager_role.id))
        expired_token = "expired-invitation-token-which-is-long-enough"
        session.add(
            EmployeeInvitation(
                organization_id=organization.id,
                employee_id=employee.id,
                created_by_user_id=manager.id,
                token_hash=hashlib.sha256(expired_token.encode("utf-8")).hexdigest(),
                expires_at=datetime.now(timezone.utc) - timedelta(days=1),
            )
        )
        await session.commit()

        with pytest.raises(HTTPException) as expired:
            await accept_employee_invite(
                EmployeeInviteAccept(token=expired_token, password="A-secure-employee-password"),
                session,
            )
        assert expired.value.status_code == 400

        with pytest.raises(HTTPException) as foreign:
            await create_employee_invite(
                foreign_employee.id,
                AuthContext(user=manager, organization=organization),
                session,
            )
        assert foreign.value.status_code == 404

    await engine.dispose()
