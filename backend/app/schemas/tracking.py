from datetime import date
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class WorkLogCreate(BaseModel):
    task_id: UUID
    employee_id: UUID
    work_date: date
    hours: float = Field(gt=0, le=24)
    summary: str = Field(min_length=2)
    blocker: str | None = None


class WorkLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    task_id: UUID
    employee_id: UUID
    work_date: date
    hours: float
    summary: str
    blocker: str | None


class DailyUpdateCreate(BaseModel):
    task_id: UUID
    employee_id: UUID
    update_date: date
    progress_percent: int = Field(ge=0, le=100)
    summary: str = Field(min_length=2)
    blocker: str | None = None
