from datetime import date
from uuid import UUID

from pydantic import BaseModel, Field


class EmployeeProfileResponse(BaseModel):
    id: UUID
    employee_code: str
    full_name: str
    email: str
    weekly_capacity_hours: float


class EmployeeWorkLogCreate(BaseModel):
    work_date: date
    hours: float = Field(gt=0, le=24)
    summary: str = Field(min_length=2)
    blocker: str | None = None
