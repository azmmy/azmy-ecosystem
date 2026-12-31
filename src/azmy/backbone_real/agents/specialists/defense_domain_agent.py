from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, List, Tuple

from ..patterns.base_gate import BaseGatePattern, BaseCheck


@dataclass(frozen=True)
class MissionBrief:
    operation_name: str
    objective: str
    domain_mode: str = "logistics_planning"  # "logistics_planning" | "readiness_audit" | "simulation"
    rules_of_engagement_verified: bool = False
    supply_days_cover: float = 7.0
    min_supply_days: float = 5.0
    hazards: tuple[str, ...] = field(default_factory=tuple)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class DefenseCheck(BaseCheck):
    """فحص أمني مخصص للمجال الدفاعي."""
    pass


@dataclass(frozen=True)
class MissionPlanPackage:
    status: str
    decision: str
    domain_mode: str
    plan_summary: str
    checks: tuple[DefenseCheck, ...] = field(default_factory=tuple)


class MissionRiskCommandGatePattern(BaseGatePattern):
    """Reusable Mission -> Risk -> CommandGate pattern for defensive logistics and readiness."""

    SUPPORTED_MODES = ("logistics_planning", "readiness_audit", "simulation")

    def build(self, brief: MissionBrief, mode: str) -> Tuple[str, List[DefenseCheck]]:
        checks: List[DefenseCheck] = []
        op = " ".join(brief.operation_name.split()).strip()
        obj = " ".join(brief.objective.split()).strip()

        if brief.min_supply_days <= 0:
            raise ValueError("min_supply_days must be greater than zero")

        if not brief.rules_of_engagement_verified:
            checks.append(DefenseCheck(
                code="UNVERIFIED_ROE",
                severity="blocking",
                message="Rules of engagement / authorization must be verified before clearance.",
            ))

        if brief.supply_days_cover < brief.min_supply_days:
            checks.append(DefenseCheck(
                code="INSUFFICIENT_SUPPLY_COVER",
                severity="warning",
                message=f"Supply cover ({brief.supply_days_cover:g}d) is below minimum ({brief.min_supply_days:g}d).",
            ))

        clean_hazards = [h.strip() for h in brief.hazards if h and h.strip()]
        haz_str = ", ".join(clean_hazards) if clean_hazards else "none"
        summary = (
            f"[{mode.upper()}] Operation: {op} | Objective: {obj} | "
            f"ROE_Verified: {brief.rules_of_engagement_verified} | "
            f"Supply: {brief.supply_days_cover:g}d/{brief.min_supply_days:g}d | "
            f"Hazards: {haz_str}"
        )

        return summary, checks


class DefenseDomainAgent:
    """Standalone specialist agent for defensive logistics, readiness checks, and simulations."""

    name: str = "defense_domain_agent"

    def __init__(self, pattern: MissionRiskCommandGatePattern | None = None) -> None:
        self.pattern = pattern or MissionRiskCommandGatePattern()

    def run(self, brief: MissionBrief) -> MissionPlanPackage:
        if not brief.operation_name or not brief.operation_name.strip():
            raise ValueError("operation_name cannot be empty")
        if not brief.objective or not brief.objective.strip():
            raise ValueError("objective cannot be empty")

        mode = self.pattern.normalize_mode(brief.domain_mode)
        summary, raw_checks = self.pattern.build(brief, mode)
        status, decision, all_checks = self.pattern.gate(raw_checks)

        # تخصيص القرار بناءً على نمط دفاعي محدد
        if status == "blocked":
            decision = "HOLD_CLEARANCE"
        elif status == "needs_review":
            decision = "REVIEW_LOGISTICS"
        else:
            decision = "APPROVE_PLAN"

        return MissionPlanPackage(
            status=status,
            decision=decision,
            domain_mode=mode,
            plan_summary=summary,
            checks=tuple(all_checks),
        )
