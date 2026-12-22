from datetime import date, datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.allocation import EmployeeAssignment
from app.models.project import Project
from app.services.employee_matching import EmployeeMatchingService


class WorkforceOptimizationService:
    async def optimize(
        self,
        db: AsyncSession,
        organization_id: UUID,
        project_id: UUID,
        required_skills: list[str],
        total_hours: float,
        start_date: date,
        end_date: date,
        max_team_size: int,
    ) -> list[dict]:
        project = await db.scalar(
            select(Project).where(
                Project.id == project_id,
                Project.organization_id == organization_id,
                Project.deleted_at.is_(None),
            )
        )
        if project is None:
            raise ValueError("Project not found")
        if end_date < start_date:
            raise ValueError("End date cannot precede start date")

        week_count = max((end_date - start_date).days / 7, 1)
        matches = await EmployeeMatchingService().rank(
            db=db,
            organization_id=organization_id,
            required_skills=required_skills,
        )

        remaining_hours = total_hours
        allocations = []
        for match in matches[:max_team_size]:
            if remaining_hours <= 0:
                break
            capacity = max(match.available_weekly_hours * week_count, 1)
            allocated = min(remaining_hours, capacity)
            weekly = round(allocated / week_count, 2)
            allocations.append({
                "employee_id": match.employee_id,
                "employee_code": match.employee_code,
                "full_name": match.full_name,
                "allocated_hours": round(allocated, 2),
                "weekly_hours": weekly,
                "rationale": match.rationale,
            })
            remaining_hours = round(remaining_hours - allocated, 2)

        if remaining_hours > 0:
            raise ValueError(
                f"Insufficient capacity: {remaining_hours:g} hours remain unallocated"
            )

        existing_assignments = (
            await db.scalars(
                select(EmployeeAssignment).where(
                    EmployeeAssignment.organization_id == organization_id,
                    EmployeeAssignment.project_id == project_id,
                    EmployeeAssignment.deleted_at.is_(None),
                    EmployeeAssignment.start_date <= end_date,
                    EmployeeAssignment.end_date >= start_date,
                )
            )
        ).all()
        if any(assignment.approved for assignment in existing_assignments):
            raise ValueError("Approved allocations overlap this project schedule")
        for assignment in existing_assignments:
            assignment.deleted_at = datetime.now(timezone.utc)

        for allocation in allocations:
            db.add(
                EmployeeAssignment(
                    organization_id=organization_id,
                    project_id=project_id,
                    employee_id=allocation["employee_id"],
                    allocated_hours=allocation["allocated_hours"],
                    weekly_hours=allocation["weekly_hours"],
                    start_date=start_date,
                    end_date=end_date,
                    approved=False,
                )
            )
        await db.commit()
        return allocations
