from datetime import date

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.v1.requirements import list_requirement_projects
from app.core.dependencies import AuthContext
from app.models.base import Base
from app.models.identity import User
from app.models.organization import Organization
from app.models.project import Project
from app.models.task import Task
from app.models.tracking import WorkLog
from app.models.workforce import Employee


@pytest.mark.asyncio
async def test_project_progress_counts_tasks_and_work_logs_per_tenant() -> None:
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
            email="manager-a@example.com",
            full_name="Manager A",
            hashed_password="not-used",
        )
        project_a = Project(organization_id=org_a.id, name="Project A", status="active")
        empty_project = Project(organization_id=org_a.id, name="Empty Project", status="draft")
        project_b = Project(organization_id=org_b.id, name="Project B", status="active")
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
        session.add_all([user_a, project_a, empty_project, project_b, employee_a, employee_b])
        await session.flush()

        completed_task = Task(
            organization_id=org_a.id,
            project_id=project_a.id,
            assignee_id=employee_a.id,
            title="Completed task",
            status="done",
            priority="medium",
            estimated_hours=2,
        )
        todo_task = Task(
            organization_id=org_a.id,
            project_id=project_a.id,
            assignee_id=employee_a.id,
            title="To-do task",
            status="todo",
            priority="medium",
            estimated_hours=3,
        )
        blocked_task = Task(
            organization_id=org_a.id,
            project_id=project_a.id,
            title="Blocked unassigned task",
            status="blocked",
            priority="high",
            estimated_hours=4,
        )
        cancelled_task = Task(
            organization_id=org_a.id,
            project_id=project_a.id,
            title="Cancelled task",
            status="cancelled",
            priority="low",
            estimated_hours=1,
        )
        foreign_task = Task(
            organization_id=org_b.id,
            project_id=project_b.id,
            assignee_id=employee_b.id,
            title="Foreign tenant task",
            status="done",
            priority="medium",
            estimated_hours=5,
        )
        session.add_all([completed_task, todo_task, blocked_task, cancelled_task, foreign_task])
        await session.flush()
        session.add_all([
            WorkLog(
                organization_id=org_a.id,
                task_id=completed_task.id,
                employee_id=employee_a.id,
                work_date=date(2026, 12, 1),
                hours=2,
                summary="Completed implementation.",
            ),
            WorkLog(
                organization_id=org_a.id,
                task_id=blocked_task.id,
                employee_id=employee_a.id,
                work_date=date(2026, 12, 2),
                hours=1.5,
                summary="Investigated blocker.",
            ),
            WorkLog(
                organization_id=org_b.id,
                task_id=foreign_task.id,
                employee_id=employee_b.id,
                work_date=date(2026, 12, 3),
                hours=20,
                summary="Other tenant work.",
            ),
        ])
        await session.commit()

        projects = await list_requirement_projects(
            AuthContext(user=user_a, organization=org_a),
            session,
        )
        progress = next(project for project in projects if project.id == project_a.id)
        empty_progress = next(project for project in projects if project.id == empty_project.id)

        assert progress.total_tasks == 3
        assert progress.completed_tasks == 1
        assert progress.todo_tasks == 1
        assert progress.blocked_tasks == 1
        assert progress.unassigned_tasks == 1
        assert progress.cancelled_tasks == 1
        assert progress.logged_hours == 3.5
        assert empty_progress.total_tasks == 0
        assert empty_progress.logged_hours == 0
        assert {project.id for project in projects} == {project_a.id, empty_project.id}

    await engine.dispose()
