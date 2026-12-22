from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import AuthContext, get_auth_context
from app.database.session import get_db
from app.models.client import Client
from app.models.project import Project, ProjectMilestone
from app.models.tracking import Deliverable
from app.models.client_portal import ClientFeedback


router = APIRouter(prefix="/portal", tags=["client-portal"])


async def get_portal_client(
    auth: AuthContext = Depends(get_auth_context),
) -> tuple[AuthContext, Client | None]:
    return auth, None


@router.get("/projects")
async def approved_projects(
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    projects = (
        await db.scalars(
            select(Project).where(
                Project.organization_id == auth.organization.id,
                Project.approved.is_(True),
                Project.deleted_at.is_(None),
            )
        )
    ).all()
    return [
        {
            "id": str(project.id),
            "name": project.name,
            "objective": project.objective,
            "status": project.status,
        }
        for project in projects
    ]


@router.get("/projects/{project_id}/milestones")
async def approved_milestones(
    project_id,
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    project = await db.scalar(
        select(Project).where(
            Project.id == project_id,
            Project.organization_id == auth.organization.id,
            Project.approved.is_(True),
            Project.deleted_at.is_(None),
        )
    )
    if project is None:
        raise HTTPException(status_code=404, detail="Approved project not found")
    milestones = (
        await db.scalars(
            select(ProjectMilestone).where(
                ProjectMilestone.project_id == project.id,
                ProjectMilestone.organization_id == auth.organization.id,
                ProjectMilestone.deleted_at.is_(None),
            )
        )
    ).all()
    return [{"id": str(item.id), "name": item.name, "status": item.status} for item in milestones]


@router.get("/projects/{project_id}/deliverables")
async def approved_deliverables(
    project_id,
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    project = await db.scalar(
        select(Project).where(
            Project.id == project_id,
            Project.organization_id == auth.organization.id,
            Project.approved.is_(True),
            Project.deleted_at.is_(None),
        )
    )
    if project is None:
        raise HTTPException(status_code=404, detail="Approved project not found")
    deliverables = (
        await db.scalars(
            select(Deliverable).where(
                Deliverable.project_id == project.id,
                Deliverable.organization_id == auth.organization.id,
                Deliverable.approved.is_(True),
                Deliverable.deleted_at.is_(None),
            )
        )
    ).all()
    return [
        {"id": str(item.id), "name": item.name, "file_url": item.file_url}
        for item in deliverables
    ]


@router.post("/projects/{project_id}/feedback")
async def submit_feedback(
    project_id,
    subject: str,
    message: str,
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    project = await db.scalar(
        select(Project).where(
            Project.id == project_id,
            Project.organization_id == auth.organization.id,
            Project.approved.is_(True),
            Project.deleted_at.is_(None),
        )
    )
    if project is None:
        raise HTTPException(status_code=404, detail="Approved project not found")
    if project.client_id is None:
        raise HTTPException(status_code=409, detail="Project is not linked to a client")
    feedback = ClientFeedback(
        organization_id=auth.organization.id,
        client_id=project.client_id,
        project_id=project.id,
        subject=subject,
        message=message,
    )
    db.add(feedback)
    await db.commit()
    await db.refresh(feedback)
    return {"id": str(feedback.id), "status": "submitted"}
