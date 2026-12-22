from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.allocation import EmployeeAssignment
from app.models.project import Project
from app.models.task import Task
from app.models.tracking import DailyUpdate, WorkLog


class InsightService:
    async def summary(self, db: AsyncSession, organization_id):
        project_count = await db.scalar(
            select(func.count(Project.id)).where(
                Project.organization_id == organization_id,
                Project.deleted_at.is_(None),
            )
        )
        open_tasks = await db.scalar(
            select(func.count(Task.id)).where(
                Task.organization_id == organization_id,
                Task.status.in_(["todo", "in_progress", "blocked", "in_review"]),
                Task.deleted_at.is_(None),
            )
        )
        blocked_tasks = await db.scalar(
            select(func.count(Task.id)).where(
                Task.organization_id == organization_id,
                Task.status == "blocked",
                Task.deleted_at.is_(None),
            )
        )
        work_logged_hours = await db.scalar(
            select(func.coalesce(func.sum(WorkLog.hours), 0)).where(
                WorkLog.organization_id == organization_id,
                WorkLog.deleted_at.is_(None),
            )
        )
        active_allocation_count = await db.scalar(
            select(func.count(EmployeeAssignment.id)).where(
                EmployeeAssignment.organization_id == organization_id,
                EmployeeAssignment.deleted_at.is_(None),
            )
        )
        updates = (
            await db.scalars(
                select(DailyUpdate).where(
                    DailyUpdate.organization_id == organization_id,
                    DailyUpdate.deleted_at.is_(None),
                )
            )
        ).all()
        blockers = [update.blocker for update in updates if update.blocker]
        risks = []
        if blocked_tasks:
            risks.append({
                "severity": "high",
                "description": f"{blocked_tasks} task(s) are currently blocked.",
            })
        if blockers:
            risks.append({
                "severity": "medium",
                "description": f"{len(blockers)} recent update(s) reported blockers.",
            })
        return {
            "project_count": project_count or 0,
            "open_task_count": open_tasks or 0,
            "blocked_task_count": blocked_tasks or 0,
            "work_logged_hours": float(work_logged_hours or 0),
            "active_allocation_count": active_allocation_count or 0,
            "risks": risks,
        }
