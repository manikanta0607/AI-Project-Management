import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.models.base import Base
from app.models.organization import Organization
from app.models.project import Project, ProjectModule
from app.models.task import Task


@pytest.mark.asyncio
async def test_task_status_transition_persists() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with Session() as session:
        org = Organization(name="Org", slug="org", status="active")
        session.add(org)
        await session.flush()
        project = Project(
            organization_id=org.id,
            name="Project",
            status="draft",
            approved=False,
        )
        session.add(project)
        await session.flush()
        task = Task(
            organization_id=org.id,
            project_id=project.id,
            title="Implement authentication",
            status="todo",
            priority="high",
            estimated_hours=8,
        )
        session.add(task)
        await session.commit()

        task.status = "in_progress"
        await session.commit()
        await session.refresh(task)
        assert task.status == "in_progress"

    await engine.dispose()
