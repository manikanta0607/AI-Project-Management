import asyncio
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.database.tenant import apply_tenant_filter
from app.models.base import Base
from app.models.organization import Organization
from app.models.identity import User


@pytest.mark.asyncio
async def test_users_are_isolated_by_organization() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    organization_a = uuid4()
    organization_b = uuid4()

    async with Session() as session:
        session.add_all(
            [
                Organization(id=organization_a, name="Company A", slug="company-a", status="active"),
                Organization(id=organization_b, name="Company B", slug="company-b", status="active"),
                User(
                    id=uuid4(),
                    organization_id=organization_a,
                    email="a@example.com",
                    full_name="User A",
                    hashed_password="not-used",
                ),
                User(
                    id=uuid4(),
                    organization_id=organization_b,
                    email="b@example.com",
                    full_name="User B",
                    hashed_password="not-used",
                ),
            ]
        )
        await session.commit()

    async with Session() as session:
        statement = apply_tenant_filter(select(User), User, organization_a)
        users = (await session.scalars(statement)).all()

        assert [user.email for user in users] == ["a@example.com"]

    await engine.dispose()
