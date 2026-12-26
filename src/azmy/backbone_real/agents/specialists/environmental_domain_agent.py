from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, List, Tuple

from ..patterns.base_gate import BaseGatePattern, BaseCheck


@dataclass(frozen=True)
class EnvironmentalBrief:
    site_name: str
    assessment_type: str
    mode: str = "impact_assessment"  # "impact_assessment" | "mitigation" | "monitoring"
    pollution_level: float = 0.0
    affected_area_sqkm: float = 1.0
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class EnvironmentalCheck(BaseCheck):
    """فحص بيئي مخصص."""
    pass


@dataclass(frozen=True)
class MitigationPlanPackage:
    status: str
    decision: str
    mode: str
    assessment_summary: str
    checks: tuple[EnvironmentalCheck, ...] = field(default_factory=tuple)


class AssessMitigateEcoGatePattern(BaseGatePattern):
    """Reusable Assess -> Mitigate -> EcoGate pattern for environmental cases."""

    SUPPORTED_MODES = ("impact_assessment", "mitigation", "monitoring")

    def build(self, brief: EnvironmentalBrief, mode: str) -> Tuple[str, List[EnvironmentalCheck]]:
        checks: List[EnvironmentalCheck] = []
        site = " ".join(brief.site_name.split()).strip()
        
        if brief.pollution_level < 0:
            raise ValueError("pollution_level cannot be negative")

        if brief.pollution_level > 100:
            checks.append(EnvironmentalCheck(
                code="CRITICAL_POLLUTION",
                severity="blocking",
                message=f"Pollution level ({brief.pollution_level}) exceeds critical threshold (100).",
            ))
        elif brief.pollution_level > 50:
            checks.append(EnvironmentalCheck(
                code="HIGH_POLLUTION",
                severity="warning",
                message=f"Pollution level ({brief.pollution_level}) is elevated; mitigation recommended.",
            ))

        if brief.affected_area_sqkm > 100:
            checks.append(EnvironmentalCheck(
                code="LARGE_AFFECTED_AREA",
                severity="warning",
                message=f"Affected area ({brief.affected_area_sqkm} sqkm) is extensive.",
            ))
            
        summary = f"[{mode.upper()}] Site: {site} | Type: {brief.assessment_type} | Pollution: {brief.pollution_level} | Area: {brief.affected_area_sqkm} sqkm"
        
        return summary, checks


class EnvironmentalDomainAgent:
    """Standalone specialist agent for environmental impact assessment and mitigation."""

    name: str = "environmental_domain_agent"

    def __init__(self, pattern: AssessMitigateEcoGatePattern | None = None) -> None:
        self.pattern = pattern or AssessMitigateEcoGatePattern()

    def run(self, brief: EnvironmentalBrief) -> MitigationPlanPackage:
        if not brief.site_name or not brief.site_name.strip():
            raise ValueError("site_name cannot be empty")
            
        mode = self.pattern.normalize_mode(brief.mode)
        summary, raw_checks = self.pattern.build(brief, mode)
        status, decision, all_checks = self.pattern.gate(raw_checks)

        if status == "blocked":
            decision = "EMERGENCY_INTERVENTION"
        elif status == "needs_review":
            decision = "MITIGATION_REQUIRED"
        else:
            decision = "APPROVE_ASSESSMENT"

        return MitigationPlanPackage(
            status=status,
            decision=decision,
            mode=mode,
            assessment_summary=summary,
            checks=tuple(all_checks),
        )
