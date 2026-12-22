from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import AuthContext, get_auth_context
from app.database.session import get_db
from app.database.tenant import apply_tenant_filter
from app.models.project import Project, ProjectModule
from app.models.task import Task
from app.models.workforce import Employee
from app.schemas.tasks import TaskCreate, TaskResponse, TaskStatusUpdate


router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.post("", response_model=TaskResponse)
async def create_task(
    request: TaskCreate,
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> TaskResponse:
    project = await db.scalar(
        select(Project).where(
            Project.id == request.project_id,
            Project.organization_id == auth.organization.id,
            Project.deleted_at.is_(None),
        )
    )
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    if request.assignee_id is not None:
        assignee = await db.scalar(
            select(Employee).where(
                Employee.id == request.assignee_id,
                Employee.organization_id == auth.organization.id,
                Employee.deleted_at.is_(None),
            )
        )
        if assignee is None:
            raise HTTPException(status_code=404, detail="Assignee not found")

    task = Task(
        organization_id=auth.organization.id,
        project_id=request.project_id,
        assignee_id=request.assignee_id,
        title=request.title,
        description=request.description,
        status="todo",
        priority=request.priority,
        estimated_hours=request.estimated_hours,
        due_date=request.due_date,
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)
    return TaskResponse.model_validate(task)


@router.get("", response_model=list[TaskResponse])
async def list_tasks(
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[TaskResponse]:
    statement = apply_tenant_filter(select(Task), Task, auth.organization.id)
    tasks = (await db.scalars(statement)).all()
    return [TaskResponse.model_validate(task) for task in tasks]


@router.patch("/{task_id}/status", response_model=TaskResponse)
async def update_task_status(
    task_id: UUID,
    request: TaskStatusUpdate,
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> TaskResponse:
    statement = apply_tenant_filter(select(Task), Task, auth.organization.id).where(Task.id == task_id)
    task = await db.scalar(statement)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    task.status = request.status
    await db.commit()
    await db.refresh(task)
    return TaskResponse.model_validate(task)


@router.post("/generate/{project_id}", response_model=list[TaskResponse])
async def generate_tasks(
    project_id: UUID,
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[TaskResponse]:
    project = await db.scalar(
        select(Project).where(
            Project.id == project_id,
            Project.organization_id == auth.organization.id,
            Project.deleted_at.is_(None),
        )
    )
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    modules = (
        await db.scalars(
            select(ProjectModule).where(
                ProjectModule.project_id == project_id,
                ProjectModule.organization_id == auth.organization.id,
                ProjectModule.deleted_at.is_(None),
            )
        )
    ).all()
    existing_titles = set(
        (
            await db.scalars(
                select(Task.title).where(
                    Task.organization_id == auth.organization.id,
                    Task.project_id == project_id,
                    Task.deleted_at.is_(None),
                )
            )
        ).all()
    )
    generated = []
    for module in modules:
        title = f"Execute {module.name}"
        if title in existing_titles:
            continue
        task = Task(
            organization_id=auth.organization.id,
            project_id=project_id,
            title=title,
            description=module.description,
            status="todo",
            priority="medium",
            estimated_hours=module.estimated_hours or 0,
        )
        db.add(task)
        generated.append(task)
        existing_titles.add(title)
    await db.commit()
    for task in generated:
        await db.refresh(task)
    return [TaskResponse.model_validate(task) for task in generated]
