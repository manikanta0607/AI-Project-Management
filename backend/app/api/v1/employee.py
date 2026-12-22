from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import AuthContext, get_auth_context
from app.database.session import get_db
from app.models.task import Task
from app.models.tracking import WorkLog
from app.models.workforce import Employee
from app.schemas.employee import EmployeeProfileResponse, EmployeeWorkLogCreate
from app.schemas.tasks import TaskResponse, TaskStatusUpdate
from app.schemas.tracking import WorkLogResponse


router = APIRouter(prefix="/employee", tags=["employee"])


async def _get_current_employee(auth: AuthContext, db: AsyncSession) -> Employee:
    linked_employees = (
        await db.scalars(
            select(Employee).where(
                Employee.organization_id == auth.organization.id,
                Employee.user_id == auth.user.id,
                Employee.deleted_at.is_(None),
            )
        )
    ).all()
    if len(linked_employees) > 1:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Multiple employee profiles are linked to this account",
        )
    if linked_employees:
        return linked_employees[0]

    employee = await db.scalar(
        select(Employee).where(
            Employee.organization_id == auth.organization.id,
            Employee.user_id.is_(None),
            Employee.email == auth.user.email.lower(),
            Employee.deleted_at.is_(None),
        )
    )
    if employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No employee profile matches this account email. Ask a manager to add your employee record with this email.",
        )
    return employee


@router.get("/me", response_model=EmployeeProfileResponse)
async def get_my_employee_profile(
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> EmployeeProfileResponse:
    employee = await _get_current_employee(auth, db)
    return EmployeeProfileResponse(
        id=employee.id,
        employee_code=employee.employee_code,
        full_name=employee.full_name,
        email=employee.email,
        weekly_capacity_hours=employee.weekly_capacity_hours,
    )


@router.get("/me/tasks", response_model=list[TaskResponse])
async def list_my_tasks(
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[TaskResponse]:
    employee = await _get_current_employee(auth, db)
    tasks = (
        await db.scalars(
            select(Task)
            .where(
                Task.organization_id == auth.organization.id,
                Task.assignee_id == employee.id,
                Task.deleted_at.is_(None),
            )
            .order_by(Task.due_date, Task.title)
        )
    ).all()
    return [TaskResponse.model_validate(task) for task in tasks]


@router.patch("/me/tasks/{task_id}/status", response_model=TaskResponse)
async def update_my_task_status(
    task_id: UUID,
    request: TaskStatusUpdate,
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> TaskResponse:
    employee = await _get_current_employee(auth, db)
    task = await db.scalar(
        select(Task).where(
            Task.id == task_id,
            Task.organization_id == auth.organization.id,
            Task.assignee_id == employee.id,
            Task.deleted_at.is_(None),
        )
    )
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assigned task not found")
    task.status = request.status
    await db.commit()
    await db.refresh(task)
    return TaskResponse.model_validate(task)


@router.get("/me/worklogs", response_model=list[WorkLogResponse])
async def list_my_work_logs(
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[WorkLogResponse]:
    employee = await _get_current_employee(auth, db)
    logs = (
        await db.scalars(
            select(WorkLog)
            .where(
                WorkLog.organization_id == auth.organization.id,
                WorkLog.employee_id == employee.id,
                WorkLog.deleted_at.is_(None),
            )
            .order_by(WorkLog.work_date.desc())
        )
    ).all()
    return [WorkLogResponse.model_validate(log) for log in logs]


@router.post(
    "/me/tasks/{task_id}/worklogs",
    response_model=WorkLogResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_my_work_log(
    task_id: UUID,
    request: EmployeeWorkLogCreate,
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> WorkLogResponse:
    employee = await _get_current_employee(auth, db)
    task = await db.scalar(
        select(Task).where(
            Task.id == task_id,
            Task.organization_id == auth.organization.id,
            Task.assignee_id == employee.id,
            Task.deleted_at.is_(None),
        )
    )
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assigned task not found")

    work_log = WorkLog(
        organization_id=auth.organization.id,
        task_id=task.id,
        employee_id=employee.id,
        work_date=request.work_date,
        hours=request.hours,
        summary=request.summary,
        blocker=request.blocker,
    )
    db.add(work_log)
    await db.commit()
    await db.refresh(work_log)
    return WorkLogResponse.model_validate(work_log)
