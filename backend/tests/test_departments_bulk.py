import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.v1.management import create_departments_bulk
from app.core.dependencies import AuthContext
from app.models.base import Base
from app.models.identity import User
from app.models.organization import Organization
from app.models.workforce import Department
from app.schemas.management import DepartmentBulkCreate


@pytest.mark.asyncio
async def test_bulk_departments_skips_existing_names_per_tenant() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with Session() as session:
        org_a = Organization(name="Org A", slug="org-a", status="active")
        org_b = Organization(name="Org B", slug="org-b", status="active")
        session.add_all([org_a, org_b])
        await session.flush()
        user_a = User(
            organization_id=org_a.id,
            email="a@example.com",
            full_name="Manager A",
            hashed_password="not-used",
        )
        user_b = User(
            organization_id=org_b.id,
            email="b@example.com",
            full_name="Manager B",
            hashed_password="not-used",
        )
        session.add_all([user_a, user_b])
        session.add(Department(organization_id=org_a.id, name="Software Engineering"))
        await session.commit()

        result = await create_departments_bulk(
            DepartmentBulkCreate(names=[
                "Software Engineering",
                "software engineering",
                "Frontend Engineering",
            ]),
            AuthContext(user=user_a, organization=org_a),
            session,
        )
        assert [item.name for item in result.created] == ["Frontend Engineering"]
        assert result.already_existing == ["Software Engineering"]

        second_tenant_result = await create_departments_bulk(
            DepartmentBulkCreate(names=["Software Engineering"]),
            AuthContext(user=user_b, organization=org_b),
            session,
        )
        assert [item.name for item in second_tenant_result.created] == ["Software Engineering"]

        org_a_departments = (
            await session.scalars(
                select(Department).where(Department.organization_id == org_a.id)
            )
        ).all()
        assert len(org_a_departments) == 2

    await engine.dispose()
