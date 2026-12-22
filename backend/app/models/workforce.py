from datetime import date, datetime
from enum import Enum
from uuid import UUID, uuid4

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, OrganizationMixin


class EmploymentStatus(str, Enum):
    ACTIVE = "active"
    ON_LEAVE = "on_leave"
    SUSPENDED = "suspended"
    TERMINATED = "terminated"


class ProficiencyLevel(str, Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"


class Department(Base, OrganizationMixin):
    __tablename__ = "departments"
    __table_args__ = (UniqueConstraint("organization_id", "name", name="uq_departments_org_name"),)

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)


class Designation(Base, OrganizationMixin):
    __tablename__ = "designations"
    __table_args__ = (UniqueConstraint("organization_id", "title", name="uq_designations_org_title"),)

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    level: Mapped[str | None] = mapped_column(String(100))


class Skill(Base, OrganizationMixin):
    __tablename__ = "skills"
    __table_args__ = (UniqueConstraint("organization_id", "name", name="uq_skills_org_name"),)

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(100), default="technical", nullable=False)


class Employee(Base, OrganizationMixin):
    __tablename__ = "employees"
    __table_args__ = (
        UniqueConstraint("organization_id", "employee_code", name="uq_employees_org_code"),
        UniqueConstraint("organization_id", "email", name="uq_employees_org_email"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    employee_code: Mapped[str] = mapped_column(String(50), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(50))
    department_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("departments.id", ondelete="SET NULL"))
    designation_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("designations.id", ondelete="SET NULL"))
    employment_status: Mapped[str] = mapped_column(String(32), default=EmploymentStatus.ACTIVE.value, nullable=False)
    joining_date: Mapped[date | None] = mapped_column()
    years_experience: Mapped[float] = mapped_column(Float, default=0, nullable=False)
    weekly_capacity_hours: Mapped[float] = mapped_column(Float, default=40, nullable=False)


class EmployeeInvitation(Base, OrganizationMixin):
    __tablename__ = "employee_invitations"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    employee_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_by_user_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class EmployeeSkill(Base, OrganizationMixin):
    __tablename__ = "employee_skills"
    __table_args__ = (UniqueConstraint("organization_id", "employee_id", "skill_id", name="uq_employee_skill"),)

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    employee_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    skill_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("skills.id", ondelete="CASCADE"), nullable=False)
    proficiency: Mapped[str] = mapped_column(String(32), default=ProficiencyLevel.BEGINNER.value, nullable=False)
    years_experience: Mapped[float] = mapped_column(Float, default=0, nullable=False)


class Certification(Base, OrganizationMixin):
    __tablename__ = "certifications"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    issuing_organization: Mapped[str | None] = mapped_column(String(255))


class EmployeeCertification(Base, OrganizationMixin):
    __tablename__ = "employee_certifications"
    __table_args__ = (UniqueConstraint("organization_id", "employee_id", "certification_id", name="uq_employee_certification"),)

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    employee_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    certification_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("certifications.id", ondelete="CASCADE"), nullable=False)
    issued_on: Mapped[date | None] = mapped_column()
    expires_on: Mapped[date | None] = mapped_column()


class EmployeeAvailability(Base, OrganizationMixin):
    __tablename__ = "employee_availability"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    employee_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    available_date: Mapped[date] = mapped_column(nullable=False)
    available_hours: Mapped[float] = mapped_column(Float, default=0, nullable=False)
    note: Mapped[str | None] = mapped_column(Text)


class EmployeeLeave(Base, OrganizationMixin):
    __tablename__ = "employee_leaves"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    employee_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    starts_at: Mapped[date] = mapped_column(nullable=False)
    ends_at: Mapped[date] = mapped_column(nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    reason: Mapped[str | None] = mapped_column(Text)
