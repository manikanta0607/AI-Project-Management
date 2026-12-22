from datetime import date
from uuid import UUID

from pydantic import BaseModel, Field


class OptimizationRequest(BaseModel):
    project_id: UUID
    required_skills: list[str] = Field(default_factory=list)
    total_hours: float = Field(gt=0)
    start_date: date
    end_date: date
    max_team_size: int = Field(default=8, ge=1, le=100)


class AllocationResponse(BaseModel):
    employee_id: UUID
    employee_code: str
    full_name: str
    allocated_hours: float
    weekly_hours: float
    rationale: str


class ProjectAllocationResponse(BaseModel):
    id: UUID
    project_id: UUID
    employee_id: UUID
    employee_code: str
    full_name: str
    allocated_hours: float
    weekly_hours: float
    start_date: date
    end_date: date
    approved: bool
