from uuid import UUID

from pydantic import BaseModel, Field


class RequirementTextAnalysisRequest(BaseModel):
    text: str = Field(min_length=1, max_length=50000)


class ProjectFromAnalysisCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    source_text: str = Field(min_length=1, max_length=50000)
    client_id: UUID | None = None
    analysis: "ProjectAnalysis"


class ProjectSummaryResponse(BaseModel):
    id: UUID
    name: str
    objective: str | None
    status: str
    complexity: str | None
    estimated_hours: int | None
    approved: bool
    client_name: str | None
    total_tasks: int = 0
    completed_tasks: int = 0
    todo_tasks: int = 0
    in_progress_tasks: int = 0
    in_review_tasks: int = 0
    blocked_tasks: int = 0
    unassigned_tasks: int = 0
    cancelled_tasks: int = 0
    logged_hours: float = 0


class ProjectApprovalResponse(BaseModel):
    id: UUID
    status: str
    approved: bool


class ProjectModuleAnalysis(BaseModel):
    name: str
    description: str
    estimated_hours: int = Field(ge=1)


class ProjectRiskAnalysis(BaseModel):
    description: str
    severity: str = Field(pattern=r"^(low|medium|high|critical)$")
    mitigation: str


class ProjectAnalysis(BaseModel):
    category: str
    objective: str
    functional_requirements: list[str]
    non_functional_requirements: list[str]
    required_skills: list[str]
    required_roles: list[str]
    modules: list[ProjectModuleAnalysis]
    complexity: str = Field(pattern=r"^(low|medium|high|critical)$")
    estimated_hours: int = Field(ge=1)
    dependencies: list[str]
    milestones: list[str]
    risks: list[ProjectRiskAnalysis]
    missing_requirements: list[str]
    assumptions: list[str]
    clarification_questions: list[str]


ProjectFromAnalysisCreate.model_rebuild()
