from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import AuthContext, get_auth_context
from app.database.session import get_db
from app.models.reporting import Notification
from app.services.insights import InsightService


router = APIRouter(tags=["insights"])


@router.get("/analytics/summary")
async def analytics_summary(
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    return await InsightService().summary(db, auth.organization.id)


@router.get("/notifications")
async def list_notifications(
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    notifications = (
        await db.scalars(
            select(Notification).where(
                Notification.organization_id == auth.organization.id,
                Notification.deleted_at.is_(None),
            )
        )
    ).all()
    return [
        {
            "id": str(notification.id),
            "title": notification.title,
            "message": notification.message,
            "is_read": notification.is_read,
        }
        for notification in notifications
    ]


@router.post("/ai/management-assistant")
async def management_assistant(
    question: str,
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    summary = await InsightService().summary(db, auth.organization.id)
    return {
        "answer": (
            f"Tenant summary: {summary['project_count']} projects, "
            f"{summary['open_task_count']} open tasks, and "
            f"{summary['blocked_task_count']} blocked tasks."
        ),
        "grounded_data": summary,
        "question": question,
    }
