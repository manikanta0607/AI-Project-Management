from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import ProjectRequirement
from app.models.workforce import Employee, EmployeeSkill, EmployeeAvailability, EmployeeLeave, Skill


PROFICIENCY_WEIGHTS = {
    "beginner": 1,
    "intermediate": 2,
    "advanced": 3,
    "expert": 4,
}


@dataclass(frozen=True)
class EmployeeMatch:
    employee_id: UUID
    employee_code: str
    full_name: str
    score: float
    matched_skills: list[str]
    missing_skills: list[str]
    available_weekly_hours: float
    rationale: str


class EmployeeMatchingService:
    async def rank(
        self,
        db: AsyncSession,
        organization_id: UUID,
        required_skills: list[str],
    ) -> list[EmployeeMatch]:
        employees = (
            await db.scalars(
                select(Employee).where(
                    Employee.organization_id == organization_id,
                    Employee.deleted_at.is_(None),
                )
            )
        ).all()

        matches = []
        normalized_required = {skill.lower() for skill in required_skills}
        for employee in employees:
            employee_skill_result = await db.execute(
                select(Skill, EmployeeSkill)
                .join(EmployeeSkill, EmployeeSkill.skill_id == Skill.id)
                .where(
                    EmployeeSkill.organization_id == organization_id,
                    EmployeeSkill.employee_id == employee.id,
                    EmployeeSkill.deleted_at.is_(None),
                    Skill.deleted_at.is_(None),
                )
            )
            employee_skills = employee_skill_result.all()

            skill_names = {skill.name.lower(): (skill.name, employee_skill) for skill, employee_skill in employee_skills}
            matched = [
                skill_names[skill.lower()][0]
                for skill in required_skills
                if skill.lower() in skill_names
            ]
            missing = [skill for skill in required_skills if skill.lower() not in skill_names]

            proficiency_score = sum(
                PROFICIENCY_WEIGHTS.get(employee_skill.proficiency.lower(), 1)
                for _, employee_skill in skill_names.values()
                if employee_skill.proficiency
            )
            experience_score = min(employee.years_experience * 2, 20)
            skill_coverage = len(matched) / len(normalized_required) if normalized_required else 0
            score = round((skill_coverage * 60) + (proficiency_score * 5) + experience_score, 2)
            score = min(score, 100)

            availability_rows = (
                await db.scalars(
                    select(EmployeeAvailability).where(
                        EmployeeAvailability.organization_id == organization_id,
                        EmployeeAvailability.employee_id == employee.id,
                        EmployeeAvailability.deleted_at.is_(None),
                    )
                )
            ).all()
            available_hours = sum(row.available_hours for row in availability_rows)
            if not availability_rows:
                available_hours = employee.weekly_capacity_hours

            approved_leave_count = (
                await db.scalar(
                    select(EmployeeLeave.id).where(
                        EmployeeLeave.organization_id == organization_id,
                        EmployeeLeave.employee_id == employee.id,
                        EmployeeLeave.status == "approved",
                        EmployeeLeave.deleted_at.is_(None),
                    )
                )
            )
            if approved_leave_count is not None:
                available_hours = max(available_hours - 8, 0)

            rationale = (
                f"{len(matched)} of {len(normalized_required)} required skills matched; "
                f"{employee.years_experience:g} years experience; "
                f"{available_hours:g} hours available."
            )
            matches.append(
                EmployeeMatch(
                    employee_id=employee.id,
                    employee_code=employee.employee_code,
                    full_name=employee.full_name,
                    score=score,
                    matched_skills=matched,
                    missing_skills=missing,
                    available_weekly_hours=available_hours,
                    rationale=rationale,
                )
            )

        return sorted(matches, key=lambda match: (-match.score, match.full_name.lower()))
