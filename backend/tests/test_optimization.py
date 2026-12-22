from datetime import date

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.v1.allocations import approve_project_allocations, list_project_allocations
from app.core.dependencies import AuthContext
from app.models.base import Base
from app.models.allocation import EmployeeAssignment
from app.models.identity import User
from app.models.organization import Organization
from app.models.project import Project
from app.models.workforce import Employee, EmployeeSkill, Skill
from app.services.workforce_optimization import WorkforceOptimizationService


@pytest.mark.asyncio
async def test_optimizer_returns_feasible_allocation_without_cross_tenant_records() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with Session() as session:
        org = Organization(name="Org A", slug="org-a", status="active")
        session.add(org)
        await session.flush()
        project = Project(
            organization_id=org.id,
            name="Optimization test",
            status="draft",
            complexity="medium",
            approved=False,
        )
        user = User(
            organization_id=org.id,
            email="manager@example.com",
            full_name="Manager",
            hashed_password="not-used",
        )
        employee = Employee(
            organization_id=org.id,
            employee_code="A1",
            full_name="Alice",
            email="alice@example.com",
            years_experience=5,
            weekly_capacity_hours=40,
        )
        session.add_all([project, employee, user])
        await session.flush()
        skill = Skill(organization_id=org.id, name="Python", category="technical")
        session.add(skill)
        await session.flush()
        session.add(EmployeeSkill(
            organization_id=org.id,
            employee_id=employee.id,
            skill_id=skill.id,
            proficiency="expert",
        ))
        await session.commit()

        allocations = await WorkforceOptimizationService().optimize(
            db=session,
            organization_id=org.id,
            project_id=project.id,
            required_skills=["Python"],
            total_hours=80,
            start_date=date(2026, 1, 1),
            end_date=date(2026, 1, 15),
            max_team_size=8,
        )
        assert allocations[0]["allocated_hours"] == 80
        assert allocations[0]["weekly_hours"] == 40

        await WorkforceOptimizationService().optimize(
            db=session,
            organization_id=org.id,
            project_id=project.id,
            required_skills=["Python"],
            total_hours=80,
            start_date=date(2026, 1, 1),
            end_date=date(2026, 1, 15),
            max_team_size=8,
        )
        active_assignments = (
            await session.scalars(
                select(EmployeeAssignment).where(
                    EmployeeAssignment.organization_id == org.id,
                    EmployeeAssignment.deleted_at.is_(None),
                )
            )
        ).all()
        assert len(active_assignments) == 1

        saved_allocations = await list_project_allocations(
            project.id,
            AuthContext(user=user, organization=org),
            session,
        )
        assert saved_allocations[0].full_name == "Alice"
        assert saved_allocations[0].approved is False

        approved_allocations = await approve_project_allocations(
            project.id,
            AuthContext(user=user, organization=org),
            session,
        )
        assert approved_allocations[0].approved is True
        with pytest.raises(ValueError, match="Approved allocations overlap"):
            await WorkforceOptimizationService().optimize(
                db=session,
                organization_id=org.id,
                project_id=project.id,
                required_skills=["Python"],
                total_hours=80,
                start_date=date(2026, 1, 1),
                end_date=date(2026, 1, 15),
                max_team_size=8,
            )

    await engine.dispose()
