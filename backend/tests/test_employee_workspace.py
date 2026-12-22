from datetime import date

import pytest
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.v1.employee import (
    create_my_work_log,
    get_my_employee_profile,
    list_my_tasks,
    list_my_work_logs,
    update_my_task_status,
)
from app.api.v1.management import create_employee
from app.core.dependencies import AuthContext
from app.models.base import Base
from app.models.identity import User
from app.models.organization import Organization
from app.models.project import Project
from app.models.task import Task
from app.models.workforce import Employee
from app.schemas.employee import EmployeeWorkLogCreate
from app.schemas.management import EmployeeCreate
from app.schemas.tasks import TaskStatusUpdate


@pytest.mark.asyncio
async def test_employee_workspace_only_exposes_and_updates_own_assigned_work() -> None:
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
            email="employee@example.com",
            full_name="Employee A",
            hashed_password="not-used",
        )
        user_b = User(
            organization_id=org_b.id,
            email="employee@example.com",
            full_name="Employee B",
            hashed_password="not-used",
        )
        user_c = User(
            organization_id=org_a.id,
            email="newhire@example.com",
            full_name="New Hire",
            hashed_password="not-used",
        )
        employee_a = Employee(
            organization_id=org_a.id,
            employee_code="A1",
            full_name="Employee A",
            email="employee@example.com",
        )
        employee_other = Employee(
            organization_id=org_a.id,
            employee_code="A2",
            full_name="Other Employee",
            email="other@example.com",
        )
        employee_b = Employee(
            organization_id=org_b.id,
            employee_code="B1",
            full_name="Employee B",
            email="employee@example.com",
        )
        project_a = Project(organization_id=org_a.id, name="Project A", status="active")
        project_b = Project(organization_id=org_b.id, name="Project B", status="active")
        session.add_all([
            user_a, user_b, user_c,
            employee_a, employee_other, employee_b,
            project_a, project_b,
        ])
        await session.flush()
        own_task = Task(
            organization_id=org_a.id,
            project_id=project_a.id,
            assignee_id=employee_a.id,
            title="Own task",
            status="todo",
            priority="medium",
            estimated_hours=4,
        )
        other_task = Task(
            organization_id=org_a.id,
            project_id=project_a.id,
            assignee_id=employee_other.id,
            title="Other employee task",
            status="todo",
            priority="medium",
            estimated_hours=4,
        )
        foreign_task = Task(
            organization_id=org_b.id,
            project_id=project_b.id,
            assignee_id=employee_b.id,
            title="Foreign tenant task",
            status="todo",
            priority="medium",
            estimated_hours=4,
        )
        session.add_all([own_task, other_task, foreign_task])
        await session.commit()

        auth_a = AuthContext(user=user_a, organization=org_a)
        profile = await get_my_employee_profile(auth_a, session)
        assert profile.id == employee_a.id
        assert [task.title for task in await list_my_tasks(auth_a, session)] == ["Own task"]

        updated = await update_my_task_status(
            own_task.id,
            TaskStatusUpdate(status="in_progress"),
            auth_a,
            session,
        )
        assert updated.status == "in_progress"

        with pytest.raises(HTTPException) as error:
            await update_my_task_status(
                foreign_task.id,
                TaskStatusUpdate(status="done"),
                auth_a,
                session,
            )
        assert error.value.status_code == 404

        work_log = await create_my_work_log(
            own_task.id,
            EmployeeWorkLogCreate(
                work_date=date.today(),
                hours=2,
                summary="Implemented assigned work.",
            ),
            auth_a,
            session,
        )
        assert work_log.employee_id == employee_a.id
        assert len(await list_my_work_logs(auth_a, session)) == 1

        linked_employee = await create_employee(
            EmployeeCreate(
                employee_code="A3",
                full_name="New Hire",
                email="newhire@example.com",
            ),
            AuthContext(user=user_a, organization=org_a),
            session,
        )
        assert linked_employee.id is not None
        new_hire_profile = await get_my_employee_profile(
            AuthContext(user=user_c, organization=org_a),
            session,
        )
        assert new_hire_profile.employee_code == "A3"

    await engine.dispose()
