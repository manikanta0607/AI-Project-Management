import pytest
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.v1.requirements import approve_project
from app.core.dependencies import AuthContext, require_manager_context
from app.models.base import Base
from app.models.identity import Role, User, UserRole
from app.models.organization import Organization
from app.models.project import Project


@pytest.mark.asyncio
async def test_project_approval_activates_drafts_is_idempotent_and_is_tenant_scoped() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with Session() as session:
        org_a = Organization(name="Org A", slug="org-a", status="active")
        org_b = Organization(name="Org B", slug="org-b", status="active")
        session.add_all([org_a, org_b])
        await session.flush()
        manager_role = Role(
            organization_id=org_a.id,
            code="company_admin",
            name="Company Administrator",
            is_system=True,
        )
        manager = User(
            organization_id=org_a.id,
            email="manager@example.com",
            full_name="Manager",
            hashed_password="not-used",
        )
        draft = Project(organization_id=org_a.id, name="Draft project", status="draft")
        foreign_project = Project(organization_id=org_b.id, name="Foreign project", status="draft")
        active_unapproved = Project(
            organization_id=org_a.id,
            name="Unexpected state",
            status="active",
            approved=False,
        )
        session.add_all([manager_role, manager, draft, foreign_project, active_unapproved])
        await session.flush()
        session.add(UserRole(user_id=manager.id, role_id=manager_role.id))
        await session.commit()

        auth = AuthContext(user=manager, organization=org_a)
        assert await require_manager_context(auth, session) == auth

        approved = await approve_project(draft.id, auth, session)
        assert approved.approved is True
        assert approved.status == "active"

        repeated = await approve_project(draft.id, auth, session)
        assert repeated == approved

        with pytest.raises(HTTPException) as foreign_error:
            await approve_project(foreign_project.id, auth, session)
        assert foreign_error.value.status_code == 404

        with pytest.raises(HTTPException) as state_error:
            await approve_project(active_unapproved.id, auth, session)
        assert state_error.value.status_code == 409

    await engine.dispose()
