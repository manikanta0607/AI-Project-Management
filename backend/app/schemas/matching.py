from uuid import UUID

from pydantic import BaseModel, Field


class MatchingRequest(BaseModel):
    required_skills: list[str] = Field(default_factory=list)


class EmployeeMatchResponse(BaseModel):
    employee_id: UUID
    employee_code: str
    full_name: str
    score: float
    matched_skills: list[str]
    missing_skills: list[str]
    available_weekly_hours: float
    rationale: str
