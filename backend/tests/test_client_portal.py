import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.models.base import Base
from app.models.organization import Organization
from app.models.project import Project


@pytest.mark.asyncio
async def test_only_approved_projects_are_visible() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with Session() as session:
        org = Organization(name="Org", slug="org", status="active")
        session.add(org)
        await session.flush()
        session.add_all([
            Project(organization_id=org.id, name="Approved", status="active", approved=True),
            Project(organization_id=org.id, name="Draft", status="draft", approved=False),
        ])
        await session.commit()

        visible = (
            await session.scalars(
                select(Project).where(
                    Project.organization_id == org.id,
                    Project.approved.is_(True),
                )
            )
        ).all()
        assert [project.name for project in visible] == ["Approved"]

    await engine.dispose()
