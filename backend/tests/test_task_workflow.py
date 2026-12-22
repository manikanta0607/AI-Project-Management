from datetime import date

import pytest
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.v1.tasks import create_task, generate_tasks, list_tasks, update_task_status
from app.api.v1.tracking import create_work_log, list_work_logs
from app.core.dependencies import AuthContext
from app.models.base import Base
from app.models.identity import User
from app.models.organization import Organization
from app.models.project import Project, ProjectModule
from app.models.workforce import Employee
from app.schemas.tasks import TaskCreate, TaskStatusUpdate
from app.schemas.tracking import WorkLogCreate


@pytest.mark.asyncio
async def test_task_workflow_generation_assignment_status_and_work_logs() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with Session() as session:
        org_a = Organization(name="Org A", slug="org-a", status="active")
        org_b = Organization(name="Org B", slug="org-b", status="active")
        session.add_all([org_a, org_b])
        await session.flush()
        user_a = User(
            organization_id=org_a.id,
            email="a@example.com",
            full_name="Manager A",
            hashed_password="not-used",
        )
        user_b = User(
            organization_id=org_b.id,
            email="b@example.com",
            full_name="Manager B",
            hashed_password="not-used",
        )
        project = Project(organization_id=org_a.id, name="Portal", status="draft")
        employee_a = Employee(
            organization_id=org_a.id,
            employee_code="EMP-A",
            full_name="Employee A",
            email="employee-a@example.com",
        )
        employee_b = Employee(
            organization_id=org_b.id,
            employee_code="EMP-B",
            full_name="Employee B",
            email="employee-b@example.com",
        )
        session.add_all([user_a, user_b, project, employee_a, employee_b])
        await session.flush()
        session.add(ProjectModule(
            organization_id=org_a.id,
            project_id=project.id,
            name="Authentication",
            description="Implement user sign-in",
            estimated_hours=12,
        ))
        await session.commit()

        auth_a = AuthContext(user=user_a, organization=org_a)
        auth_b = AuthContext(user=user_b, organization=org_b)
        generated = await generate_tasks(project.id, auth_a, session)
        assert [task.title for task in generated] == ["Execute Authentication"]
        assert await generate_tasks(project.id, auth_a, session) == []

        with pytest.raises(HTTPException) as assignment_error:
            await create_task(
                TaskCreate(
                    project_id=project.id,
                    assignee_id=employee_b.id,
                    title="Cross-tenant assignment",
                ),
                auth_a,
                session,
            )
        assert assignment_error.value.status_code == 404

        task = await create_task(
            TaskCreate(
                project_id=project.id,
                assignee_id=employee_a.id,
                title="Manual review",
                priority="high",
                estimated_hours=2,
            ),
            auth_a,
            session,
        )
        updated_task = await update_task_status(
            task.id,
            TaskStatusUpdate(status="in_progress"),
            auth_a,
            session,
        )
        assert updated_task.status == "in_progress"

        with pytest.raises(HTTPException) as employee_error:
            await create_work_log(
                WorkLogCreate(
                    task_id=task.id,
                    employee_id=employee_b.id,
                    work_date=date.today(),
                    hours=1,
                    summary="Cross-tenant work log",
                ),
                auth_a,
                session,
            )
        assert employee_error.value.status_code == 404

        work_log = await create_work_log(
            WorkLogCreate(
                task_id=task.id,
                employee_id=employee_a.id,
                work_date=date.today(),
                hours=1.5,
                summary="Completed the review checklist.",
                blocker="Waiting for product sign-off",
            ),
            auth_a,
            session,
        )
        assert work_log.hours == 1.5
        assert work_log.blocker == "Waiting for product sign-off"
        assert len(await list_tasks(auth_a, session)) == 2
        assert len(await list_work_logs(auth_a, session)) == 1
        assert await list_tasks(auth_b, session) == []

    await engine.dispose()
