from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class NicheResearchBrief:
    branch_name: str
    layer: str = "micro_niche"  # "niche" | "mini_niche" | "micro_niche"
    usage_growth_pct: float = 0.0  # positive = rise, negative = decline
    demand_growth_pct: float = 0.0  # positive = rise, negative = decline
    sample_size: int = 100
    min_sample_size: int = 20
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class NicheGrowthCheck:
    code: str
    severity: str
    message: str


@dataclass(frozen=True)
class NicheGrowthPackage:
    status: str
    decision: str
    layer: str
    usage_trend: str  # "rising" | "declining" | "flat"
    demand_trend: str  # "rising" | "declining" | "flat"
    spread_pct: float
    infographic_summary: str
    checks: tuple[NicheGrowthCheck, ...] = field(default_factory=tuple)


class ScopeGrowthInfographicGatePattern:
    """Reusable ScopeLayer -> GrowthAudit -> InfographicGate pattern for niche/mini/micro branches."""

    SUPPORTED_LAYERS = ("niche", "mini_niche", "micro_niche")

    def normalize_layer(self, layer: str) -> str:
        norm = layer.strip().lower().replace("-", "_").replace(" ", "_")
        if norm not in self.SUPPORTED_LAYERS:
            raise ValueError(
                f"Unsupported layer '{layer}'. Expected one of {self.SUPPORTED_LAYERS}."
            )
        return norm

    @staticmethod
    def classify_trend(rate_pct: float) -> str:
        if rate_pct > 0.0:
            return "rising"
        if rate_pct < 0.0:
            return "declining"
        return "flat"

    def audit(
        self, brief: NicheResearchBrief, layer: str
    ) -> tuple[str, str, float, str, list[NicheGrowthCheck]]:
        checks: list[NicheGrowthCheck] = []
        branch = " ".join(brief.branch_name.split()).strip()

        if brief.min_sample_size < 1:
            raise ValueError("min_sample_size must be at least 1")
        if brief.sample_size < 0:
            raise ValueError("sample_size cannot be negative")

        usage_trend = self.classify_trend(brief.usage_growth_pct)
        demand_trend = self.classify_trend(brief.demand_growth_pct)
        spread = round(brief.demand_growth_pct - brief.usage_growth_pct, 4)

        if brief.sample_size < brief.min_sample_size:
            checks.append(
                NicheGrowthCheck(
                    code="LOW_SAMPLE_SIZE",
                    severity="blocking",
                    message=(
                        f"Sample size ({brief.sample_size}) is below min_sample_size ({brief.min_sample_size})."
                    ),
                )
            )

        if usage_trend == "declining" and demand_trend == "declining":
            checks.append(
                NicheGrowthCheck(
                    code="DUAL_CONTRACTION",
                    severity="blocking",
                    message=(
                        (
                f"Both usage ({brief.usage_growth_pct:+.2f}%) and "
                f"demand ({brief.demand_growth_pct:+.2f}%) are declining."
            )
                    ),
                )
            )
        elif usage_trend == "declining" or demand_trend == "declining":
            checks.append(
                NicheGrowthCheck(
                    code="PARTIAL_DECLINE",
                    severity="warning",
                    message=(
                        f"Partial decline detected: usage={brief.usage_growth_pct:+.2f}% ({usage_trend}), "
                        f"demand={brief.demand_growth_pct:+.2f}% ({demand_trend})."
                    ),
                )
            )

        if abs(spread) >= 25.0:
            checks.append(
                NicheGrowthCheck(
                    code="WIDE_USAGE_DEMAND_SPREAD",
                    severity="warning",
                    message=(
                        f"Spread between demand and usage is {spread:+.2f} percentage points."
                    ),
                )
            )

        infographic = (
            f"[INFOGRAPHIC | {layer.upper()}] Branch: {branch} | "
            f"Usage: {brief.usage_growth_pct:+.2f}% ({usage_trend}) | "
            f"Demand: {brief.demand_growth_pct:+.2f}% ({demand_trend}) | "
            f"Spread(D-U): {spread:+.2f}pp | Samples: {brief.sample_size}/{brief.min_sample_size}"
        )
        return usage_trend, demand_trend, spread, infographic, checks

    def gate(
        self, checks: list[NicheGrowthCheck]
    ) -> tuple[str, str, list[NicheGrowthCheck]]:
        items = list(checks)
        if any(c.severity == "blocking" for c in items):
            return ("blocked", "REJECT_BRANCH", items)
        if items:
            return ("needs_review", "MONITOR_BRANCH", items)
        return ("ready", "APPROVE_BRANCH", items)


class NicheGrowthDomainAgent:
    """Standalone specialist agent for niche, mini-niche, and micro-niche growth/decline tracking."""

    name: str = "niche_growth_domain_agent"

    def __init__(
        self, pattern: ScopeGrowthInfographicGatePattern | None = None
    ) -> None:
        self.pattern = pattern or ScopeGrowthInfographicGatePattern()

    def run(self, brief: NicheResearchBrief) -> NicheGrowthPackage:
        if not brief.branch_name or not brief.branch_name.strip():
            raise ValueError("branch_name cannot be empty")

        layer = self.pattern.normalize_layer(brief.layer)
        usage_trend, demand_trend, spread, infographic, raw_checks = self.pattern.audit(
            brief, layer
        )
        status, decision, all_checks = self.pattern.gate(raw_checks)

        return NicheGrowthPackage(
            status=status,
            decision=decision,
            layer=layer,
            usage_trend=usage_trend,
            demand_trend=demand_trend,
            spread_pct=spread,
            infographic_summary=infographic,
            checks=tuple(all_checks),
        )
