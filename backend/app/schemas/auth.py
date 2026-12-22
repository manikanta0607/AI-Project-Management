from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class OrganizationRegistration(BaseModel):
    organization_name: str = Field(min_length=2, max_length=255)
    organization_slug: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=255)
    billing_email: EmailStr | None = None
    admin_full_name: str = Field(min_length=2, max_length=255)
    admin_email: EmailStr
    password: str = Field(min_length=12, max_length=128)


class LoginRequest(BaseModel):
    organization_slug: str
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


class EmployeeInviteAccept(BaseModel):
    token: str = Field(min_length=32, max_length=512)
    password: str = Field(min_length=12, max_length=128)


class CurrentUserResponse(BaseModel):
    id: UUID
    organization_id: UUID
    email: str
    full_name: str
    is_super_admin: bool
