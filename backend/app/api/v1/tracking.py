from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import AuthContext, get_auth_context
from app.database.session import get_db
from app.database.tenant import apply_tenant_filter
from app.models.task import Task
from app.models.tracking import DailyUpdate, WorkLog
from app.models.workforce import Employee
from app.schemas.tracking import DailyUpdateCreate, WorkLogCreate, WorkLogResponse


router = APIRouter(tags=["tracking"])


@router.post("/worklogs", response_model=WorkLogResponse)
async def create_work_log(
    request: WorkLogCreate,
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> WorkLogResponse:
    task = await db.scalar(
        apply_tenant_filter(select(Task), Task, auth.organization.id).where(Task.id == request.task_id)
    )
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    employee = await db.scalar(
        select(Employee).where(
            Employee.id == request.employee_id,
            Employee.organization_id == auth.organization.id,
            Employee.deleted_at.is_(None),
        )
    )
    if employee is None:
        raise HTTPException(status_code=404, detail="Employee not found")

    work_log = WorkLog(
        organization_id=auth.organization.id,
        task_id=request.task_id,
        employee_id=request.employee_id,
        work_date=request.work_date,
        hours=request.hours,
        summary=request.summary,
        blocker=request.blocker,
    )
    db.add(work_log)
    await db.commit()
    await db.refresh(work_log)
    return WorkLogResponse.model_validate(work_log)


@router.get("/worklogs", response_model=list[WorkLogResponse])
async def list_work_logs(
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[WorkLogResponse]:
    statement = apply_tenant_filter(select(WorkLog), WorkLog, auth.organization.id)
    logs = (await db.scalars(statement)).all()
    return [WorkLogResponse.model_validate(log) for log in logs]


@router.post("/daily-updates")
async def create_daily_update(
    request: DailyUpdateCreate,
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    task = await db.scalar(
        apply_tenant_filter(select(Task), Task, auth.organization.id).where(Task.id == request.task_id)
    )
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    update = DailyUpdate(
        organization_id=auth.organization.id,
        task_id=request.task_id,
        employee_id=request.employee_id,
        update_date=request.update_date,
        progress_percent=request.progress_percent,
        summary=request.summary,
        blocker=request.blocker,
    )
    db.add(update)
    await db.commit()
    await db.refresh(update)
    return {"id": str(update.id), "progress_percent": update.progress_percent}
