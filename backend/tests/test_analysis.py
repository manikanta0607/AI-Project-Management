import pytest

from app.services.requirement_analysis import RequirementAnalyzer


@pytest.mark.asyncio
async def test_deterministic_fallback_does_not_invent_budget_or_deadline() -> None:
    analysis, source = await RequirementAnalyzer().analyze_with_source(
        "Build a React and Python application with authentication."
    )

    assert source == "deterministic-fallback"
    assert "React" in analysis.required_skills
    assert "Python" in analysis.required_skills
    assert "Budget" in analysis.missing_requirements
    assert "Deadline or target timeline" in analysis.missing_requirements
