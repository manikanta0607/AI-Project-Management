import json
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pypdf import PdfReader
from docx import Document
from sqlalchemy import and_, case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import AuthContext, get_auth_context, require_manager_context
from app.database.session import get_db
from app.models.client import Client
from app.models.project import Project, ProjectMilestone, ProjectModule, ProjectRequirement, ProjectRisk
from app.models.task import Task
from app.models.tracking import WorkLog
from app.schemas.analysis import (
    ProjectAnalysis,
    ProjectApprovalResponse,
    ProjectFromAnalysisCreate,
    ProjectSummaryResponse,
    RequirementTextAnalysisRequest,
)
from app.services.requirement_analysis import RequirementAnalyzer


router = APIRouter(prefix="/requirements", tags=["requirements"])


async def extract_text(file: UploadFile) -> str:
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    filename = (file.filename or "").lower()
    if filename.endswith(".txt"):
        return content.decode("utf-8-sig")
    if filename.endswith(".pdf"):
        from io import BytesIO
        reader = PdfReader(BytesIO(content))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if filename.endswith(".docx"):
        from io import BytesIO
        document = Document(BytesIO(content))
        return "\n".join(paragraph.text for paragraph in document.paragraphs)
    raise HTTPException(status_code=400, detail="Use TXT, PDF, or DOCX")


@router.post("/analyze")
async def analyze_requirements(
    text: str = "",
    file: UploadFile | None = File(default=None),
    auth: AuthContext = Depends(get_auth_context),
):
    source_text = text.strip()
    if file is not None:
        source_text = (await extract_text(file)).strip()
    if not source_text:
        raise HTTPException(status_code=400, detail="Requirements text or document is required")

    analysis, source = await RequirementAnalyzer().analyze_with_source(source_text)
    return {
        "source": source,
        "analysis": analysis.model_dump(),
    }


@router.post("/analyze-text")
async def analyze_requirement_text(
    request: RequirementTextAnalysisRequest,
    auth: AuthContext = Depends(get_auth_context),
):
    source_text = request.text.strip()
    if not source_text:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Requirements text is required")
    analysis, source = await RequirementAnalyzer().analyze_with_source(source_text)
    return {
        "source": source,
        "analysis": analysis.model_dump(),
    }


async def _persist_project_from_analysis(
    *,
    name: str,
    source_text: str,
    analysis: ProjectAnalysis,
    client_id: UUID | None,
    auth: AuthContext,
    db: AsyncSession,
) -> tuple[Project, str | None]:
    client_name = None
    if client_id is not None:
        client = await db.scalar(
            select(Client).where(
                Client.id == client_id,
                Client.organization_id == auth.organization.id,
                Client.deleted_at.is_(None),
            )
        )
        if client is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client not found")
        client_name = client.name

    project = Project(
        organization_id=auth.organization.id,
        client_id=client_id,
        name=name,
        objective=analysis.objective,
        status="draft",
        complexity=analysis.complexity,
        estimated_hours=analysis.estimated_hours,
        approved=False,
    )
    db.add(project)
    await db.flush()

    db.add(ProjectRequirement(
        organization_id=auth.organization.id,
        project_id=project.id,
        source_text=source_text,
        analysis_json=json.dumps(analysis.model_dump()),
    ))
    for module in analysis.modules:
        db.add(ProjectModule(
            organization_id=auth.organization.id,
            project_id=project.id,
            name=module.name,
            description=module.description,
            estimated_hours=module.estimated_hours,
        ))
    for milestone in analysis.milestones:
        db.add(ProjectMilestone(
            organization_id=auth.organization.id,
            project_id=project.id,
            name=milestone,
        ))
    for risk in analysis.risks:
        db.add(ProjectRisk(
            organization_id=auth.organization.id,
            project_id=project.id,
            description=risk.description,
            severity=risk.severity,
            mitigation=risk.mitigation,
        ))

    await db.commit()
    await db.refresh(project)
    return project, client_name


@router.get("/projects", response_model=list[ProjectSummaryResponse])
async def list_requirement_projects(
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[ProjectSummaryResponse]:
    task_progress = (
        select(
            Task.project_id.label("project_id"),
            func.count(case((Task.status != "cancelled", Task.id))).label("total_tasks"),
            func.count(case((Task.status == "done", Task.id))).label("completed_tasks"),
            func.count(case((Task.status == "todo", Task.id))).label("todo_tasks"),
            func.count(case((Task.status == "in_progress", Task.id))).label("in_progress_tasks"),
            func.count(case((Task.status == "in_review", Task.id))).label("in_review_tasks"),
            func.count(case((Task.status == "blocked", Task.id))).label("blocked_tasks"),
            func.count(
                case((and_(Task.status != "cancelled", Task.assignee_id.is_(None)), Task.id))
            ).label("unassigned_tasks"),
            func.count(case((Task.status == "cancelled", Task.id))).label("cancelled_tasks"),
        )
        .where(
            Task.organization_id == auth.organization.id,
            Task.deleted_at.is_(None),
        )
        .group_by(Task.project_id)
        .subquery()
    )
    project_work_hours = (
        select(
            Task.project_id.label("project_id"),
            func.coalesce(func.sum(WorkLog.hours), 0).label("logged_hours"),
        )
        .join(
            WorkLog,
            and_(
                WorkLog.task_id == Task.id,
                WorkLog.organization_id == auth.organization.id,
                WorkLog.deleted_at.is_(None),
            ),
        )
        .where(
            Task.organization_id == auth.organization.id,
            Task.deleted_at.is_(None),
        )
        .group_by(Task.project_id)
        .subquery()
    )
    rows = (
        await db.execute(
            select(
                Project,
                Client.name,
                task_progress.c.total_tasks,
                task_progress.c.completed_tasks,
                task_progress.c.todo_tasks,
                task_progress.c.in_progress_tasks,
                task_progress.c.in_review_tasks,
                task_progress.c.blocked_tasks,
                task_progress.c.unassigned_tasks,
                task_progress.c.cancelled_tasks,
                func.coalesce(project_work_hours.c.logged_hours, 0).label("logged_hours"),
            )
            .outerjoin(
                Client,
                and_(
                    Client.id == Project.client_id,
                    Client.organization_id == auth.organization.id,
                    Client.deleted_at.is_(None),
                ),
            )
            .outerjoin(task_progress, task_progress.c.project_id == Project.id)
            .outerjoin(project_work_hours, project_work_hours.c.project_id == Project.id)
            .where(
                Project.organization_id == auth.organization.id,
                Project.deleted_at.is_(None),
            )
            .order_by(Project.created_at.desc())
        )
    ).all()
    return [
        ProjectSummaryResponse(
            id=project.id,
            name=project.name,
            objective=project.objective,
            status=project.status,
            complexity=project.complexity,
            estimated_hours=project.estimated_hours,
            approved=project.approved,
            client_name=client_name,
            total_tasks=total_tasks or 0,
            completed_tasks=completed_tasks or 0,
            todo_tasks=todo_tasks or 0,
            in_progress_tasks=in_progress_tasks or 0,
            in_review_tasks=in_review_tasks or 0,
            blocked_tasks=blocked_tasks or 0,
            unassigned_tasks=unassigned_tasks or 0,
            cancelled_tasks=cancelled_tasks or 0,
            logged_hours=float(logged_hours or 0),
        )
        for (
            project,
            client_name,
            total_tasks,
            completed_tasks,
            todo_tasks,
            in_progress_tasks,
            in_review_tasks,
            blocked_tasks,
            unassigned_tasks,
            cancelled_tasks,
            logged_hours,
        ) in rows
    ]


@router.post("/projects/{project_id}/approve", response_model=ProjectApprovalResponse)
async def approve_project(
    project_id: UUID,
    auth: AuthContext = Depends(require_manager_context),
    db: AsyncSession = Depends(get_db),
) -> ProjectApprovalResponse:
    project = await db.scalar(
        select(Project).where(
            Project.id == project_id,
            Project.organization_id == auth.organization.id,
            Project.deleted_at.is_(None),
        )
    )
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    if project.approved:
        return ProjectApprovalResponse(id=project.id, status=project.status, approved=True)
    if project.status != "draft":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only draft projects can be approved",
        )

    project.approved = True
    project.status = "active"
    await db.commit()
    await db.refresh(project)
    return ProjectApprovalResponse(id=project.id, status=project.status, approved=project.approved)


@router.post("/projects/from-analysis", response_model=ProjectSummaryResponse, status_code=status.HTTP_201_CREATED)
async def create_project_from_analysis_request(
    request: ProjectFromAnalysisCreate,
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> ProjectSummaryResponse:
    project, client_name = await _persist_project_from_analysis(
        name=request.name,
        source_text=request.source_text,
        analysis=request.analysis,
        client_id=request.client_id,
        auth=auth,
        db=db,
    )
    return ProjectSummaryResponse(
        id=project.id,
        name=project.name,
        objective=project.objective,
        status=project.status,
        complexity=project.complexity,
        estimated_hours=project.estimated_hours,
        approved=project.approved,
        client_name=client_name,
    )


@router.post("/projects")
async def create_project_from_analysis(
    analysis: ProjectAnalysis,
    name: str,
    source_text: str,
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    project, _client_name = await _persist_project_from_analysis(
        name=name,
        source_text=source_text,
        analysis=analysis,
        client_id=None,
        auth=auth,
        db=db,
    )
    return {"id": str(project.id), "approved": project.approved, "status": project.status}
