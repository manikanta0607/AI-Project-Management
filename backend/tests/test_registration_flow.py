import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.v1.auth import login, register_organization
from app.models.base import Base
from app.schemas.auth import LoginRequest, OrganizationRegistration


@pytest.mark.asyncio
async def test_new_organization_can_register_then_sign_in() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with Session() as session:
        await register_organization(
            OrganizationRegistration(
                organization_name="Registration Test",
                organization_slug="registration-test",
                admin_full_name="Test Admin",
                admin_email="test-admin@example.com",
                password="a-very-secure-password",
            ),
            session,
        )
        tokens = await login(
            LoginRequest(
                organization_slug="registration-test",
                email="test-admin@example.com",
                password="a-very-secure-password",
            ),
            session,
        )

        assert tokens.access_token
        assert tokens.refresh_token

    await engine.dispose()
