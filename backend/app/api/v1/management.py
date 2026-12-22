import csv
import hashlib
import io
import secrets
from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from openpyxl import load_workbook
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import AuthContext, get_auth_context, require_manager_context
from app.database.session import get_db
from app.database.tenant import apply_tenant_filter
from app.models.client import Client
from app.models.identity import User
from app.models.workforce import Department, Employee, EmployeeInvitation, EmployeeSkill, Skill
from app.schemas.management import (
    ClientCreate,
    ClientResponse,
    DepartmentCreate,
    DepartmentBulkCreate,
    DepartmentBulkResponse,
    DepartmentResponse,
    EmployeeCreate,
    EmployeeInviteResponse,
    EmployeeResponse,
    EmployeeSkillCreate,
    EmployeeSkillResponse,
    SkillBulkCreate,
    SkillBulkResponse,
    SkillCreate,
    SkillResponse,
)


router = APIRouter(tags=["management"])


@router.post("/departments", response_model=DepartmentResponse, status_code=status.HTTP_201_CREATED)
async def create_department(
    request: DepartmentCreate,
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> DepartmentResponse:
    department = Department(
        organization_id=auth.organization.id,
        name=request.name,
        description=request.description,
    )
    db.add(department)
    await db.commit()
    await db.refresh(department)
    return DepartmentResponse(id=department.id, name=department.name, description=department.description)


@router.get("/departments", response_model=list[DepartmentResponse])
async def list_departments(auth: AuthContext = Depends(get_auth_context), db: AsyncSession = Depends(get_db)):
    statement = apply_tenant_filter(select(Department), Department, auth.organization.id)
    departments = (await db.scalars(statement)).all()
    return [DepartmentResponse(id=item.id, name=item.name, description=item.description) for item in departments]


@router.post("/departments/bulk", response_model=DepartmentBulkResponse)
async def create_departments_bulk(
    request: DepartmentBulkCreate,
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> DepartmentBulkResponse:
    requested_names: dict[str, str] = {}
    for name in request.names:
        normalized = name.strip()
        if normalized:
            requested_names.setdefault(normalized.lower(), normalized)

    if not requested_names:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Provide at least one department name")

    existing_departments = (
        await db.scalars(
            select(Department).where(
                Department.organization_id == auth.organization.id,
                Department.deleted_at.is_(None),
                func.lower(Department.name).in_([name.lower() for name in requested_names.values()]),
            )
        )
    ).all()
    existing_by_name = {item.name.lower(): item for item in existing_departments}

    created_records = []
    already_existing = []
    for normalized, name in requested_names.items():
        existing = existing_by_name.get(normalized)
        if existing is not None:
            already_existing.append(existing.name)
            continue
        department = Department(organization_id=auth.organization.id, name=name)
        db.add(department)
        created_records.append(department)

    await db.flush()
    await db.commit()
    return DepartmentBulkResponse(
        created=[
            DepartmentResponse(id=item.id, name=item.name, description=item.description)
            for item in created_records
        ],
        already_existing=already_existing,
    )


@router.post("/skills", response_model=SkillResponse, status_code=status.HTTP_201_CREATED)
async def create_skill(
    request: SkillCreate,
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> SkillResponse:
    skill = Skill(organization_id=auth.organization.id, name=request.name, category=request.category)
    db.add(skill)
    await db.commit()
    await db.refresh(skill)
    return SkillResponse(id=skill.id, name=skill.name, category=skill.category)


@router.get("/skills", response_model=list[SkillResponse])
async def list_skills(auth: AuthContext = Depends(get_auth_context), db: AsyncSession = Depends(get_db)):
    statement = apply_tenant_filter(select(Skill), Skill, auth.organization.id)
    skills = (await db.scalars(statement)).all()
    return [SkillResponse(id=item.id, name=item.name, category=item.category) for item in skills]


@router.post("/skills/bulk", response_model=SkillBulkResponse)
async def create_skills_bulk(
    request: SkillBulkCreate,
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> SkillBulkResponse:
    requested_names: dict[str, str] = {}
    for name in request.names:
        normalized = name.strip()
        if normalized:
            requested_names.setdefault(normalized.lower(), normalized)

    if not requested_names:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Provide at least one skill name")

    existing_skills = (
        await db.scalars(
            select(Skill).where(
                Skill.organization_id == auth.organization.id,
                Skill.deleted_at.is_(None),
                func.lower(Skill.name).in_(list(requested_names)),
            )
        )
    ).all()
    existing_by_name = {item.name.lower(): item for item in existing_skills}

    created_records = []
    already_existing = []
    for normalized, name in requested_names.items():
        existing = existing_by_name.get(normalized)
        if existing is not None:
            already_existing.append(existing.name)
            continue
        skill = Skill(organization_id=auth.organization.id, name=name, category="technical")
        db.add(skill)
        created_records.append(skill)

    await db.flush()
    await db.commit()
    return SkillBulkResponse(
        created=[SkillResponse(id=item.id, name=item.name, category=item.category) for item in created_records],
        already_existing=already_existing,
    )


@router.post("/employees", response_model=EmployeeResponse, status_code=status.HTTP_201_CREATED)
async def create_employee(
    request: EmployeeCreate,
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> EmployeeResponse:
    existing = await db.scalar(
        select(Employee).where(
            Employee.organization_id == auth.organization.id,
            Employee.employee_code == request.employee_code,
            Employee.deleted_at.is_(None),
        )
    )
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Employee code already exists")

    linked_user = await db.scalar(
        select(User).where(
            User.organization_id == auth.organization.id,
            User.email == str(request.email).lower(),
            User.deleted_at.is_(None),
        )
    )
    employee = Employee(
        organization_id=auth.organization.id,
        user_id=linked_user.id if linked_user else None,
        employee_code=request.employee_code,
        full_name=request.full_name,
        email=str(request.email).lower(),
        phone=request.phone,
        department_id=request.department_id,
        designation_id=request.designation_id,
        joining_date=request.joining_date,
        years_experience=request.years_experience,
        weekly_capacity_hours=request.weekly_capacity_hours,
    )
    db.add(employee)
    await db.commit()
    await db.refresh(employee)
    return EmployeeResponse(
        id=employee.id,
        employee_code=employee.employee_code,
        full_name=employee.full_name,
        email=employee.email,
        employment_status=employee.employment_status,
        weekly_capacity_hours=employee.weekly_capacity_hours,
        has_account=employee.user_id is not None,
    )


@router.get("/employees", response_model=list[EmployeeResponse])
async def list_employees(auth: AuthContext = Depends(get_auth_context), db: AsyncSession = Depends(get_db)):
    statement = apply_tenant_filter(select(Employee), Employee, auth.organization.id)
    employees = (await db.scalars(statement)).all()
    return [
        EmployeeResponse(
            id=item.id,
            employee_code=item.employee_code,
            full_name=item.full_name,
            email=item.email,
            employment_status=item.employment_status,
            weekly_capacity_hours=item.weekly_capacity_hours,
            has_account=item.user_id is not None,
        )
        for item in employees
    ]


@router.post(
    "/employees/{employee_id}/invite",
    response_model=EmployeeInviteResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_employee_invite(
    employee_id: UUID,
    auth: AuthContext = Depends(require_manager_context),
    db: AsyncSession = Depends(get_db),
) -> EmployeeInviteResponse:
    employee = await db.scalar(
        select(Employee).where(
            Employee.id == employee_id,
            Employee.organization_id == auth.organization.id,
            Employee.deleted_at.is_(None),
        )
    )
    if employee is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")
    if employee.user_id is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Employee already has an account")

    existing_user = await db.scalar(
        select(User).where(
            User.organization_id == auth.organization.id,
            User.email == employee.email.lower(),
            User.deleted_at.is_(None),
        )
    )
    if existing_user is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account already exists for this email")

    now = datetime.now(timezone.utc)
    old_invitations = (
        await db.scalars(
            select(EmployeeInvitation).where(
                EmployeeInvitation.organization_id == auth.organization.id,
                EmployeeInvitation.employee_id == employee.id,
                EmployeeInvitation.accepted_at.is_(None),
                EmployeeInvitation.revoked_at.is_(None),
                EmployeeInvitation.deleted_at.is_(None),
            )
        )
    ).all()
    for old_invitation in old_invitations:
        old_invitation.revoked_at = now

    token = secrets.token_urlsafe(32)
    invitation = EmployeeInvitation(
        organization_id=auth.organization.id,
        employee_id=employee.id,
        created_by_user_id=auth.user.id,
        token_hash=hashlib.sha256(token.encode("utf-8")).hexdigest(),
        expires_at=now + timedelta(days=7),
    )
    db.add(invitation)
    await db.commit()
    await db.refresh(invitation)
    expires_at = invitation.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    return EmployeeInviteResponse(token=token, expires_at=expires_at)


@router.get("/employees/{employee_id}/skills", response_model=list[EmployeeSkillResponse])
async def list_employee_skills(
    employee_id: UUID,
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[EmployeeSkillResponse]:
    employee = await db.scalar(
        select(Employee).where(
            Employee.id == employee_id,
            Employee.organization_id == auth.organization.id,
            Employee.deleted_at.is_(None),
        )
    )
    if employee is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")

    rows = (
        await db.execute(
            select(EmployeeSkill, Skill)
            .join(Skill, Skill.id == EmployeeSkill.skill_id)
            .where(
                EmployeeSkill.organization_id == auth.organization.id,
                EmployeeSkill.employee_id == employee.id,
                EmployeeSkill.deleted_at.is_(None),
                Skill.organization_id == auth.organization.id,
                Skill.deleted_at.is_(None),
            )
        )
    ).all()
    return [
        EmployeeSkillResponse(
            id=employee_skill.id,
            skill_id=skill.id,
            skill_name=skill.name,
            proficiency=employee_skill.proficiency,
            years_experience=employee_skill.years_experience,
        )
        for employee_skill, skill in rows
    ]


@router.post(
    "/employees/{employee_id}/skills",
    response_model=EmployeeSkillResponse,
    status_code=status.HTTP_201_CREATED,
)
async def assign_employee_skill(
    employee_id: UUID,
    request: EmployeeSkillCreate,
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> EmployeeSkillResponse:
    employee = await db.scalar(
        select(Employee).where(
            Employee.id == employee_id,
            Employee.organization_id == auth.organization.id,
            Employee.deleted_at.is_(None),
        )
    )
    if employee is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")

    skill = await db.scalar(
        select(Skill).where(
            Skill.id == request.skill_id,
            Skill.organization_id == auth.organization.id,
            Skill.deleted_at.is_(None),
        )
    )
    if skill is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found")

    existing = await db.scalar(
        select(EmployeeSkill).where(
            EmployeeSkill.organization_id == auth.organization.id,
            EmployeeSkill.employee_id == employee.id,
            EmployeeSkill.skill_id == skill.id,
            EmployeeSkill.deleted_at.is_(None),
        )
    )
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Skill is already assigned to this employee")

    employee_skill = EmployeeSkill(
        organization_id=auth.organization.id,
        employee_id=employee.id,
        skill_id=skill.id,
        proficiency=request.proficiency,
        years_experience=request.years_experience,
    )
    db.add(employee_skill)
    await db.commit()
    await db.refresh(employee_skill)
    return EmployeeSkillResponse(
        id=employee_skill.id,
        skill_id=skill.id,
        skill_name=skill.name,
        proficiency=employee_skill.proficiency,
        years_experience=employee_skill.years_experience,
    )


@router.post("/clients", response_model=ClientResponse, status_code=status.HTTP_201_CREATED)
async def create_client(
    request: ClientCreate,
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> ClientResponse:
    client = Client(
        organization_id=auth.organization.id,
        name=request.name,
        contact_person=request.contact_person,
        email=str(request.email).lower() if request.email else None,
        phone=request.phone,
        industry=request.industry,
        address=request.address,
        notes=request.notes,
    )
    db.add(client)
    await db.commit()
    await db.refresh(client)
    return ClientResponse(
        id=client.id,
        name=client.name,
        contact_person=client.contact_person,
        email=client.email,
        phone=client.phone,
        industry=client.industry,
    )


@router.get("/clients", response_model=list[ClientResponse])
async def list_clients(auth: AuthContext = Depends(get_auth_context), db: AsyncSession = Depends(get_db)):
    statement = apply_tenant_filter(select(Client), Client, auth.organization.id)
    clients = (await db.scalars(statement)).all()
    return [
        ClientResponse(
            id=item.id,
            name=item.name,
            contact_person=item.contact_person,
            email=item.email,
            phone=item.phone,
            industry=item.industry,
        )
        for item in clients
    ]


@router.post("/employees/import")
async def import_employees(
    file: UploadFile,
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
):
    content = await file.read()
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty")

    rows: list[dict[str, str]] = []
    filename = (file.filename or "").lower()
    if filename.endswith(".csv"):
        rows = list(csv.DictReader(io.StringIO(content.decode("utf-8-sig"))))
    elif filename.endswith(".xlsx"):
        workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        sheet = workbook.active
        headers = [str(value).strip() if value is not None else "" for value in next(sheet.iter_rows(min_row=1, max_row=1))]
        for values in sheet.iter_rows(min_row=2, values_only=True):
            rows.append({header: "" if value is None else str(value).strip() for header, value in zip(headers, values)})
    else:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Use a CSV or XLSX file")

    imported = 0
    for row in rows:
        employee_code = row.get("employee_code", "").strip()
        full_name = row.get("full_name", "").strip()
        email = row.get("email", "").strip().lower()
        if not employee_code or not full_name or not email:
            continue
        existing = await db.scalar(
            select(Employee).where(
                Employee.organization_id == auth.organization.id,
                Employee.employee_code == employee_code,
                Employee.deleted_at.is_(None),
            )
        )
        if existing is not None:
            continue
        db.add(
            Employee(
                organization_id=auth.organization.id,
                employee_code=employee_code,
                full_name=full_name,
                email=email,
                phone=row.get("phone") or None,
            )
        )
        imported += 1

    await db.commit()
    return {"imported": imported}
