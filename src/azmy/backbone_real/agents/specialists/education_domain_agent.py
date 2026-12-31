from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, List, Tuple

from ..patterns.base_gate import BaseGatePattern, BaseCheck


@dataclass(frozen=True)
class SyllabusBrief:
    subject: str
    topic: str
    mode: str = "lesson_planning"  # "lesson_planning" | "assessment" | "review"
    grade_level: str = "high_school"
    duration_minutes: int = 45
    prerequisites: tuple[str, ...] = field(default_factory=tuple)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class EducationCheck(BaseCheck):
    """فحص تعليمي مخصص."""
    pass


@dataclass(frozen=True)
class LessonPlanPackage:
    status: str
    decision: str
    mode: str
    lesson_summary: str
    checks: tuple[EducationCheck, ...] = field(default_factory=tuple)


class SyllabusLessonMasteryGatePattern(BaseGatePattern):
    """Reusable Syllabus -> Lesson -> MasteryGate pattern for education."""

    SUPPORTED_MODES = ("lesson_planning", "assessment", "review")

    def build(self, brief: SyllabusBrief, mode: str) -> Tuple[str, List[EducationCheck]]:
        checks: List[EducationCheck] = []
        subj = " ".join(brief.subject.split()).strip()
        topic = " ".join(brief.topic.split()).strip()

        if brief.duration_minutes <= 0:
            raise ValueError("duration_minutes must be greater than zero")

        if brief.duration_minutes > 120:
            checks.append(EducationCheck(
                code="EXCESSIVE_DURATION",
                severity="warning",
                message=f"Duration ({brief.duration_minutes}m) exceeds recommended 120m limit.",
            ))

        if not brief.prerequisites:
            checks.append(EducationCheck(
                code="MISSING_PREREQUISITES",
                severity="info",
                message="No prerequisites specified; consider adding foundational requirements.",
            ))

        prereq_str = ", ".join(brief.prerequisites) if brief.prerequisites else "none"
        summary = (
            f"[{mode.upper()}] Subject: {subj} | Topic: {topic} | "
            f"Grade: {brief.grade_level} | Duration: {brief.duration_minutes}m | "
            f"Prerequisites: {prereq_str}"
        )

        return summary, checks


class EducationDomainAgent:
    """Standalone specialist agent for educational planning and assessment."""

    name: str = "education_domain_agent"

    def __init__(self, pattern: SyllabusLessonMasteryGatePattern | None = None) -> None:
        self.pattern = pattern or SyllabusLessonMasteryGatePattern()

    def run(self, brief: SyllabusBrief) -> LessonPlanPackage:
        if not brief.subject or not brief.subject.strip():
            raise ValueError("subject cannot be empty")
        if not brief.topic or not brief.topic.strip():
            raise ValueError("topic cannot be empty")

        mode = self.pattern.normalize_mode(brief.mode)
        summary, raw_checks = self.pattern.build(brief, mode)
        status, decision, all_checks = self.pattern.gate(raw_checks)

        if status == "blocked":
            decision = "HOLD_LESSON"
        elif status == "needs_review":
            decision = "REVIEW_SYLLABUS"
        else:
            decision = "APPROVE_LESSON"

        return LessonPlanPackage(
            status=status,
            decision=decision,
            mode=mode,
            lesson_summary=summary,
            checks=tuple(all_checks),
        )


# Alias for backward compatibility
LessonBrief = SyllabusBrief
