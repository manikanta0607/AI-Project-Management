from datetime import date
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class TaskCreate(BaseModel):
    project_id: UUID
    assignee_id: UUID | None = None
    title: str = Field(min_length=2, max_length=255)
    description: str | None = None
    priority: str = Field(default="medium", pattern=r"^(low|medium|high|critical)$")
    estimated_hours: float = Field(default=0, ge=0)
    due_date: date | None = None


class TaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    assignee_id: UUID | None
    title: str
    description: str | None
    status: str
    priority: str
    estimated_hours: float
    due_date: date | None


class TaskStatusUpdate(BaseModel):
    status: str = Field(pattern=r"^(todo|in_progress|blocked|in_review|done|cancelled)$")
