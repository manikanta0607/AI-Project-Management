import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.models.base import Base
from app.models.organization import Organization
from app.models.workforce import Employee, EmployeeSkill, Skill
from app.services.employee_matching import EmployeeMatchingService


@pytest.mark.asyncio
async def test_matching_returns_only_real_tenant_employees_and_ranks_them() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with Session() as session:
        org_a = Organization(name="Org A", slug="org-a", status="active")
        org_b = Organization(name="Org B", slug="org-b", status="active")
        session.add_all([org_a, org_b])
        await session.flush()

        employee_a = Employee(
            organization_id=org_a.id,
            employee_code="A1",
            full_name="Alice",
            email="alice@example.com",
            years_experience=5,
            weekly_capacity_hours=40,
        )
        employee_b = Employee(
            organization_id=org_b.id,
            employee_code="B1",
            full_name="Bob",
            email="bob@example.com",
            years_experience=10,
            weekly_capacity_hours=40,
        )
        session.add_all([employee_a, employee_b])
        await session.flush()

        react = Skill(organization_id=org_a.id, name="React", category="technical")
        python = Skill(organization_id=org_a.id, name="Python", category="technical")
        session.add_all([react, python])
        await session.flush()
        session.add_all([
            EmployeeSkill(
                organization_id=org_a.id,
                employee_id=employee_a.id,
                skill_id=react.id,
                proficiency="expert",
                years_experience=5,
            ),
            EmployeeSkill(
                organization_id=org_a.id,
                employee_id=employee_a.id,
                skill_id=python.id,
                proficiency="advanced",
                years_experience=4,
            ),
        ])
        await session.commit()

        matches = await EmployeeMatchingService().rank(
            db=session,
            organization_id=org_a.id,
            required_skills=["React", "Python"],
        )
        assert len(matches) == 1
        assert matches[0].employee_code == "A1"
        assert matches[0].matched_skills == ["React", "Python"]

    await engine.dispose()
