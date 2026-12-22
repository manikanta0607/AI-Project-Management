from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.security import create_access_token, hash_password, verify_password
from app.models.base import Base
from app.models.organization import Organization
from app.models.identity import Role, User


@pytest.mark.asyncio
async def test_password_hashing_and_access_token() -> None:
    hashed = hash_password("A-secure-password!")

    assert verify_password("A-secure-password!", hashed)
    assert not verify_password("Wrong-password!", hashed)

    user_id = uuid4()
    organization_id = uuid4()
    token = create_access_token(user_id, organization_id)
    assert isinstance(token, str)
    assert len(token) > 20


@pytest.mark.asyncio
async def test_registration_models_persist_in_separate_organization() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with Session() as session:
        organization = Organization(name="Example Co", slug="example-co", status="active")
        session.add(organization)
        await session.flush()
        role = Role(
            organization_id=organization.id,
            code="company_admin",
            name="Company Administrator",
            is_system=True,
        )
        session.add(role)
        session.add(
            User(
                organization_id=organization.id,
                email="admin@example.com",
                full_name="Platform Admin",
                hashed_password=hash_password("A-secure-password!"),
                is_active=True,
                email_verified=False,
            )
        )
        await session.commit()

    await engine.dispose()
