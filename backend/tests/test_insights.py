from datetime import date

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.models.base import Base
from app.models.allocation import EmployeeAssignment
from app.models.organization import Organization
from app.models.project import Project
from app.models.task import Task
from app.models.tracking import WorkLog
from app.models.workforce import Employee
from app.services.insights import InsightService


@pytest.mark.asyncio
async def test_insights_only_count_tenant_projects_and_tasks() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with Session() as session:
        org_a = Organization(name="A", slug="a", status="active")
        org_b = Organization(name="B", slug="b", status="active")
        session.add_all([org_a, org_b])
        await session.flush()
        project_a = Project(organization_id=org_a.id, name="A1", status="active", approved=True)
        project_b = Project(organization_id=org_b.id, name="B1", status="active", approved=True)
        employee_a = Employee(
            organization_id=org_a.id,
            employee_code="A1",
            full_name="Alice",
            email="alice@example.com",
        )
        employee_b = Employee(
            organization_id=org_b.id,
            employee_code="B1",
            full_name="Bob",
            email="bob@example.com",
        )
        session.add_all([project_a, project_b, employee_a, employee_b])
        await session.flush()
        task_a = Task(
            organization_id=org_a.id,
            project_id=project_a.id,
            title="Blocked task",
            status="blocked",
            priority="high",
            estimated_hours=4,
        )
        task_b = Task(
            organization_id=org_b.id,
            project_id=project_b.id,
            title="Other tenant task",
            status="todo",
            priority="medium",
            estimated_hours=2,
        )
        session.add_all([task_a, task_b])
        await session.flush()
        session.add_all([
            WorkLog(
                organization_id=org_a.id,
                task_id=task_a.id,
                employee_id=employee_a.id,
                work_date=date(2026, 1, 1),
                hours=2.5,
                summary="Completed implementation.",
            ),
            WorkLog(
                organization_id=org_b.id,
                task_id=task_b.id,
                employee_id=employee_b.id,
                work_date=date(2026, 1, 1),
                hours=8,
                summary="Other tenant work.",
            ),
            EmployeeAssignment(
                organization_id=org_a.id,
                project_id=project_a.id,
                employee_id=employee_a.id,
                allocated_hours=10,
                weekly_hours=5,
                start_date=date(2026, 1, 1),
                end_date=date(2026, 1, 15),
            ),
            EmployeeAssignment(
                organization_id=org_b.id,
                project_id=project_b.id,
                employee_id=employee_b.id,
                allocated_hours=40,
                weekly_hours=20,
                start_date=date(2026, 1, 1),
                end_date=date(2026, 1, 15),
            ),
        ])
        await session.commit()

        summary = await InsightService().summary(session, org_a.id)
        assert summary["project_count"] == 1
        assert summary["open_task_count"] == 1
        assert summary["blocked_task_count"] == 1
        assert summary["work_logged_hours"] == 2.5
        assert summary["active_allocation_count"] == 1

    await engine.dispose()
