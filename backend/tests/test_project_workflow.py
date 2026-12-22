import pytest
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.v1.requirements import create_project_from_analysis_request, list_requirement_projects
from app.core.dependencies import AuthContext
from app.models.base import Base
from app.models.client import Client
from app.models.identity import User
from app.models.organization import Organization
from app.models.project import ProjectModule, ProjectRequirement
from app.schemas.analysis import (
    ProjectAnalysis,
    ProjectFromAnalysisCreate,
    ProjectModuleAnalysis,
    ProjectRiskAnalysis,
)


def project_request(client_id) -> ProjectFromAnalysisCreate:
    return ProjectFromAnalysisCreate(
        name="Customer Portal",
        source_text="Build a secure customer portal using React and Python.",
        client_id=client_id,
        analysis=ProjectAnalysis(
            category="Software project",
            objective="Build a customer portal.",
            functional_requirements=["Customers can sign in."],
            non_functional_requirements=["Protect customer data."],
            required_skills=["React", "Python"],
            required_roles=["Software Engineer"],
            modules=[
                ProjectModuleAnalysis(
                    name="Authentication",
                    description="Customer sign-in",
                    estimated_hours=12,
                )
            ],
            complexity="medium",
            estimated_hours=12,
            dependencies=[],
            milestones=["Authentication complete"],
            risks=[
                ProjectRiskAnalysis(
                    description="Sensitive customer data",
                    severity="high",
                    mitigation="Apply access controls",
                )
            ],
            missing_requirements=[],
            assumptions=[],
            clarification_questions=[],
        ),
    )


@pytest.mark.asyncio
async def test_project_workflow_saves_analysis_and_scopes_clients_and_projects() -> None:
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
        client_a = Client(organization_id=org_a.id, name="Client A")
        client_b = Client(organization_id=org_b.id, name="Client B")
        session.add_all([user_a, user_b, client_a, client_b])
        await session.commit()

        created = await create_project_from_analysis_request(
            project_request(client_a.id),
            AuthContext(user=user_a, organization=org_a),
            session,
        )
        assert created.name == "Customer Portal"
        assert created.client_name == "Client A"
        assert created.approved is False

        modules = (await session.scalars(select(ProjectModule).where(
            ProjectModule.organization_id == org_a.id,
        ))).all()
        requirements = (await session.scalars(select(ProjectRequirement).where(
            ProjectRequirement.organization_id == org_a.id,
        ))).all()
        assert [module.name for module in modules] == ["Authentication"]
        assert "Build a secure customer portal" in requirements[0].source_text

        with pytest.raises(HTTPException) as error:
            await create_project_from_analysis_request(
                project_request(client_b.id),
                AuthContext(user=user_a, organization=org_a),
                session,
            )
        assert error.value.status_code == 404

        await create_project_from_analysis_request(
            project_request(None),
            AuthContext(user=user_b, organization=org_b),
            session,
        )
        visible_projects = await list_requirement_projects(
            AuthContext(user=user_a, organization=org_a),
            session,
        )
        assert [project.name for project in visible_projects] == ["Customer Portal"]

    await engine.dispose()
