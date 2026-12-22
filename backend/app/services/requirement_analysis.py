import json
import re

import httpx

from app.core.config import get_settings
from app.schemas.analysis import ProjectAnalysis


class RequirementAnalyzer:
    async def analyze(self, text: str) -> ProjectAnalysis:
        settings = get_settings()
        if settings.ai_api_key and settings.ai_provider_url:
            provider_result = await self._provider_analysis(text, settings)
            if provider_result is not None:
                return provider_result
        return self._deterministic_analysis(text)

    async def analyze_with_source(self, text: str) -> tuple[ProjectAnalysis, str]:
        settings = get_settings()
        if settings.ai_api_key and settings.ai_provider_url:
            provider_result = await self._provider_analysis(text, settings)
            if provider_result is not None:
                return provider_result, "ai-provider"
        return self._deterministic_analysis(text), "deterministic-fallback"

    async def _provider_analysis(self, text: str, settings) -> ProjectAnalysis | None:
        prompt = (
            "Analyze the project requirements and return one JSON object only. "
            "Do not invent scope, budget, or deadline. Use empty lists and clarification "
            "questions when information is missing. "
            f"Requirements:\n{text}"
        )
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.post(
                    settings.ai_provider_url,
                    headers={"Authorization": f"Bearer {settings.ai_api_key}", "Content-Type": "application/json"},
                    json={
                        "model": settings.ai_model,
                        "messages": [
                            {"role": "system", "content": "You are a project requirements analyst."},
                            {"role": "user", "content": prompt},
                        ],
                        "response_format": {"type": "json_object"},
                    },
                )
                response.raise_for_status()
                content = response.json()["choices"][0]["message"]["content"]
                return ProjectAnalysis.model_validate(json.loads(content))
        except (httpx.HTTPError, KeyError, json.JSONDecodeError, ValueError):
            return None

    def _deterministic_analysis(self, text: str) -> ProjectAnalysis:
        normalized = text.lower()
        skills = []
        skill_patterns = {
            "React": "react",
            "Node.js": "node",
            "Python": "python",
            "PostgreSQL": "postgresql",
            "FastAPI": "fastapi",
            "TypeScript": "typescript",
            "Docker": "docker",
            "Cloud": "cloud",
        }
        for skill, pattern in skill_patterns.items():
            if pattern in normalized:
                skills.append(skill)

        modules = []
        for name in ("Authentication", "Core application", "Reporting"):
            if name.lower() in normalized or name == "Core application":
                modules.append({
                    "name": name,
                    "description": f"{name} module derived only from the submitted requirement text.",
                    "estimated_hours": 40,
                })

        missing = []
        questions = []
        if not re.search(r"\b(deadline|within|months?|weeks?|days?)\b", normalized):
            missing.append("Deadline or target timeline")
            questions.append("What deadline or target timeline should this project use?")
        if not re.search(r"\b(budget|cost)\b", normalized):
            missing.append("Budget")
            questions.append("Is a budget or cost constraint required?")
        if not re.search(r"\b(users?|customers?|employees?)\b", normalized):
            missing.append("Expected user volume")
            questions.append("How many users or customers should the system support?")

        return ProjectAnalysis(
            category="Software project",
            objective=text.strip()[:500] if text.strip() else "Requirements text was not provided.",
            functional_requirements=[],
            non_functional_requirements=[],
            required_skills=skills,
            required_roles=["Project Manager", "Software Engineer"] if text.strip() else [],
            modules=modules,
            complexity="medium",
            estimated_hours=sum(module["estimated_hours"] for module in modules),
            dependencies=[],
            milestones=[],
            risks=[],
            missing_requirements=missing,
            assumptions=[],
            clarification_questions=questions,
        )
