from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, List, Tuple

from ..patterns.base_gate import BaseGatePattern, BaseCheck


@dataclass(frozen=True)
class AthleteBrief:
    athlete_name: str
    sport: str
    mode: str = "training_plan"  # "training_plan" | "readiness_check" | "recovery"
    current_load: float = 50.0
    max_capacity: float = 100.0
    injury_history: tuple[str, ...] = field(default_factory=tuple)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class SportsCheck(BaseCheck):
    """فحص رياضي مخصص."""
    pass


@dataclass(frozen=True)
class TrainingPlanPackage:
    status: str
    decision: str
    mode: str
    plan_summary: str
    checks: tuple[SportsCheck, ...] = field(default_factory=tuple)


class LoadReadinessLoadGatePattern(BaseGatePattern):
    """Reusable Load -> Readiness -> LoadGate pattern for sports and athletics."""

    SUPPORTED_MODES = ("training_plan", "readiness_check", "recovery")

    def build(self, brief: AthleteBrief, mode: str) -> Tuple[str, List[SportsCheck]]:
        checks: List[SportsCheck] = []
        athlete = " ".join(brief.athlete_name.split()).strip()

        if brief.current_load < 0 or brief.max_capacity <= 0:
            raise ValueError("Invalid load values")

        load_ratio = brief.current_load / brief.max_capacity
        if load_ratio > 1.0:
            checks.append(SportsCheck(
                code="OVERLOAD_RISK",
                severity="blocking",
                message=f"Current load ({brief.current_load}) exceeds max capacity ({brief.max_capacity}).",
            ))
        elif load_ratio > 0.85:
            checks.append(SportsCheck(
                code="HIGH_LOAD_WARNING",
                severity="warning",
                message=f"Load ratio ({load_ratio:.2f}) is approaching capacity limit.",
            ))

        if brief.injury_history:
            checks.append(SportsCheck(
                code="INJURY_HISTORY_NOTED",
                severity="info",
                message=f"Athlete has injury history: {', '.join(brief.injury_history)}.",
            ))

        summary = (
            f"[{mode.upper()}] Athlete: {athlete} | Sport: {brief.sport} | "
            f"Load: {brief.current_load}/{brief.max_capacity} | "
            f"Injuries: {len(brief.injury_history)}"
        )

        return summary, checks


class SportsDomainAgent:
    """Standalone specialist agent for athletic training and readiness assessment."""

    name: str = "sports_domain_agent"

    def __init__(self, pattern: LoadReadinessLoadGatePattern | None = None) -> None:
        self.pattern = pattern or LoadReadinessLoadGatePattern()

    def run(self, brief: AthleteBrief) -> TrainingPlanPackage:
        if not brief.athlete_name or not brief.athlete_name.strip():
            raise ValueError("athlete_name cannot be empty")

        mode = self.pattern.normalize_mode(brief.mode)
        summary, raw_checks = self.pattern.build(brief, mode)
        status, decision, all_checks = self.pattern.gate(raw_checks)

        if status == "blocked":
            decision = "REDUCE_LOAD"
        elif status == "needs_review":
            decision = "MONITOR_CLOSELY"
        else:
            decision = "APPROVE_TRAINING"

        return TrainingPlanPackage(
            status=status,
            decision=decision,
            mode=mode,
            plan_summary=summary,
            checks=tuple(all_checks),
        )


# Alias for backward compatibility
TrainingBrief = AthleteBrief
