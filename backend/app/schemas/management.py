from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class DepartmentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None


class DepartmentResponse(BaseModel):
    id: UUID
    name: str
    description: str | None = None


class DepartmentBulkCreate(BaseModel):
    names: list[str] = Field(min_length=1, max_length=50)


class DepartmentBulkResponse(BaseModel):
    created: list[DepartmentResponse]
    already_existing: list[str]


class SkillCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    category: str = "technical"


class SkillResponse(BaseModel):
    id: UUID
    name: str
    category: str


class SkillBulkCreate(BaseModel):
    names: list[str] = Field(min_length=1, max_length=200)


class SkillBulkResponse(BaseModel):
    created: list[SkillResponse]
    already_existing: list[str]


class EmployeeCreate(BaseModel):
    employee_code: str = Field(min_length=1, max_length=50)
    full_name: str = Field(min_length=2, max_length=255)
    email: EmailStr
    phone: str | None = None
    department_id: UUID | None = None
    designation_id: UUID | None = None
    joining_date: date | None = None
    years_experience: float = Field(default=0, ge=0)
    weekly_capacity_hours: float = Field(default=40, ge=1, le=168)


class EmployeeResponse(BaseModel):
    id: UUID
    employee_code: str
    full_name: str
    email: str
    employment_status: str
    weekly_capacity_hours: float
    has_account: bool = False


class EmployeeInviteResponse(BaseModel):
    token: str
    expires_at: datetime


class EmployeeSkillCreate(BaseModel):
    skill_id: UUID
    proficiency: str = Field(pattern=r"^(beginner|intermediate|advanced|expert)$")
    years_experience: float = Field(default=0, ge=0)


class EmployeeSkillResponse(BaseModel):
    id: UUID
    skill_id: UUID
    skill_name: str
    proficiency: str
    years_experience: float


class ClientCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    contact_person: str | None = None
    email: EmailStr | None = None
    phone: str | None = None
    industry: str | None = None
    address: str | None = None
    notes: str | None = None


class ClientResponse(BaseModel):
    id: UUID
    name: str
    contact_person: str | None = None
    email: str | None = None
    phone: str | None = None
    industry: str | None = None
