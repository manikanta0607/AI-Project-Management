import pytest
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.v1.management import assign_employee_skill
from app.core.dependencies import AuthContext
from app.models.base import Base
from app.models.identity import User
from app.models.organization import Organization
from app.models.workforce import Employee, EmployeeSkill, Skill
from app.schemas.management import EmployeeSkillCreate
from app.services.employee_matching import EmployeeMatchingService


@pytest.mark.asyncio
async def test_employee_skill_assignment_is_tenant_scoped_and_used_in_matching() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with Session() as session:
        org_a = Organization(name="Org A", slug="org-a", status="active")
        org_b = Organization(name="Org B", slug="org-b", status="active")
        session.add_all([org_a, org_b])
        await session.flush()
        user = User(
            organization_id=org_a.id,
            email="manager@example.com",
            full_name="Manager",
            hashed_password="not-used",
        )
        employee = Employee(
            organization_id=org_a.id,
            employee_code="EMP-1",
            full_name="Jordan Lee",
            email="jordan@example.com",
            years_experience=4,
        )
        local_skill = Skill(organization_id=org_a.id, name="React", category="technical")
        foreign_skill = Skill(organization_id=org_b.id, name="Python", category="technical")
        session.add_all([user, employee, local_skill, foreign_skill])
        await session.commit()

        auth = AuthContext(user=user, organization=org_a)
        assigned = await assign_employee_skill(
            employee_id=employee.id,
            request=EmployeeSkillCreate(
                skill_id=local_skill.id,
                proficiency="advanced",
                years_experience=3,
            ),
            auth=auth,
            db=session,
        )
        assert assigned.skill_name == "React"

        matches = await EmployeeMatchingService().rank(
            session,
            org_a.id,
            ["React"],
        )
        assert matches[0].matched_skills == ["React"]

        with pytest.raises(HTTPException) as error:
            await assign_employee_skill(
                employee_id=employee.id,
                request=EmployeeSkillCreate(
                    skill_id=foreign_skill.id,
                    proficiency="expert",
                    years_experience=2,
                ),
                auth=auth,
                db=session,
            )
        assert error.value.status_code == 404

        rows = (await session.scalars(
            select(EmployeeSkill).where(
                EmployeeSkill.organization_id == org_a.id,
            )
        )).all()
        assert len(rows) == 1

    await engine.dispose()
