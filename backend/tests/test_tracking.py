from datetime import date

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.models.base import Base
from app.models.organization import Organization
from app.models.project import Project
from app.models.task import Task
from app.models.tracking import WorkLog
from app.models.workforce import Employee


@pytest.mark.asyncio
async def test_work_log_persists_for_tenant_and_task() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with Session() as session:
        org = Organization(name="Org", slug="org", status="active")
        session.add(org)
        await session.flush()
        project = Project(organization_id=org.id, name="Project", status="active", approved=True)
        session.add(project)
        await session.flush()
        task = Task(
            organization_id=org.id,
            project_id=project.id,
            title="Task",
            status="in_progress",
            priority="high",
            estimated_hours=8,
        )
        session.add(task)
        await session.flush()
        employee = Employee(
            organization_id=org.id,
            employee_code="EMP-1",
            full_name="Employee",
            email="employee@example.com",
        )
        session.add(employee)
        await session.flush()

        log = WorkLog(
            organization_id=org.id,
            task_id=task.id,
            employee_id=employee.id,
            work_date=date(2026, 1, 1),
            hours=4,
            summary="Implemented the first milestone.",
        )
        session.add(log)
        await session.commit()
        await session.refresh(log)
        assert log.hours == 4

    await engine.dispose()
