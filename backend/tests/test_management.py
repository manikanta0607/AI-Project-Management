import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.database.tenant import apply_tenant_filter
from app.models.base import Base
from app.models.organization import Organization
from app.models.workforce import Employee


@pytest.mark.asyncio
async def test_employee_records_are_tenant_scoped() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with Session() as session:
        org_a = Organization(name="Org A", slug="org-a", status="active")
        org_b = Organization(name="Org B", slug="org-b", status="active")
        session.add_all([org_a, org_b])
        await session.flush()
        session.add_all([
            Employee(
                organization_id=org_a.id,
                employee_code="EMP-A",
                full_name="A Employee",
                email="a@example.com",
            ),
            Employee(
                organization_id=org_b.id,
                employee_code="EMP-B",
                full_name="B Employee",
                email="b@example.com",
            ),
        ])
        await session.commit()

    async with Session() as session:
        statement = apply_tenant_filter(select(Employee), Employee, org_a.id)
        employees = (await session.scalars(statement)).all()
        assert [employee.employee_code for employee in employees] == ["EMP-A"]

    await engine.dispose()
