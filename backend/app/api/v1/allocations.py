from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import AuthContext, get_auth_context
from app.database.session import get_db
from app.models.allocation import EmployeeAssignment
from app.models.project import Project
from app.models.workforce import Employee
from app.schemas.matching import EmployeeMatchResponse, MatchingRequest
from app.schemas.optimization import AllocationResponse, OptimizationRequest, ProjectAllocationResponse
from app.services.employee_matching import EmployeeMatchingService
from app.services.workforce_optimization import WorkforceOptimizationService


router = APIRouter(prefix="/allocations", tags=["allocations"])


@router.get("/projects/{project_id}", response_model=list[ProjectAllocationResponse])
async def list_project_allocations(
    project_id: UUID,
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[ProjectAllocationResponse]:
    project = await db.scalar(
        select(Project).where(
            Project.id == project_id,
            Project.organization_id == auth.organization.id,
            Project.deleted_at.is_(None),
        )
    )
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    rows = (
        await db.execute(
            select(EmployeeAssignment, Employee)
            .join(Employee, Employee.id == EmployeeAssignment.employee_id)
            .where(
                EmployeeAssignment.project_id == project_id,
                EmployeeAssignment.organization_id == auth.organization.id,
                EmployeeAssignment.deleted_at.is_(None),
                Employee.organization_id == auth.organization.id,
                Employee.deleted_at.is_(None),
            )
            .order_by(EmployeeAssignment.start_date, Employee.full_name)
        )
    ).all()
    return [
        ProjectAllocationResponse(
            id=assignment.id,
            project_id=assignment.project_id,
            employee_id=assignment.employee_id,
            employee_code=employee.employee_code,
            full_name=employee.full_name,
            allocated_hours=assignment.allocated_hours,
            weekly_hours=assignment.weekly_hours,
            start_date=assignment.start_date,
            end_date=assignment.end_date,
            approved=assignment.approved,
        )
        for assignment, employee in rows
    ]


@router.post("/projects/{project_id}/approve", response_model=list[ProjectAllocationResponse])
async def approve_project_allocations(
    project_id: UUID,
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[ProjectAllocationResponse]:
    project = await db.scalar(
        select(Project).where(
            Project.id == project_id,
            Project.organization_id == auth.organization.id,
            Project.deleted_at.is_(None),
        )
    )
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    assignments = (
        await db.scalars(
            select(EmployeeAssignment).where(
                EmployeeAssignment.project_id == project_id,
                EmployeeAssignment.organization_id == auth.organization.id,
                EmployeeAssignment.deleted_at.is_(None),
            )
        )
    ).all()
    if not assignments:
        raise HTTPException(status_code=409, detail="There are no allocations to approve")

    for assignment in assignments:
        assignment.approved = True
    await db.commit()
    return await list_project_allocations(project_id, auth, db)


@router.post("/matches", response_model=list[EmployeeMatchResponse])
async def match_employees(
    request: MatchingRequest,
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[EmployeeMatchResponse]:
    matches = await EmployeeMatchingService().rank(
        db=db,
        organization_id=auth.organization.id,
        required_skills=request.required_skills,
    )
    return [
        EmployeeMatchResponse(
            employee_id=match.employee_id,
            employee_code=match.employee_code,
            full_name=match.full_name,
            score=match.score,
            matched_skills=match.matched_skills,
            missing_skills=match.missing_skills,
            available_weekly_hours=match.available_weekly_hours,
            rationale=match.rationale,
        )
        for match in matches
    ]


@router.post("/optimize", response_model=list[AllocationResponse])
async def optimize_workforce(
    request: OptimizationRequest,
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[AllocationResponse]:
    try:
        allocations = await WorkforceOptimizationService().optimize(
            db=db,
            organization_id=auth.organization.id,
            project_id=request.project_id,
            required_skills=request.required_skills,
            total_hours=request.total_hours,
            start_date=request.start_date,
            end_date=request.end_date,
            max_team_size=request.max_team_size,
        )
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    return [AllocationResponse(**allocation) for allocation in allocations]
