from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ChemistryReadingBrief:
    subject_label: str
    marker_name: str  # e.g. "glucose", "electrolytes", "hydration_index", "lactate", "alt_ast", "creatinine"
    current_value: float
    min_target: float
    max_target: float
    mode: str = "monitoring"  # "monitoring" | "hydration" | "metabolic_panel"
    previous_value: float | None = None
    critical_low: float | None = None
    critical_high: float | None = None
    unit: str = "unit"
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class BioChemistryCheck:
    code: str
    severity: str
    message: str


@dataclass(frozen=True)
class ChemistryTrackPackage:
    status: str
    decision: str
    mode: str
    marker_name: str
    delta_from_prev: float | None
    track_summary: str
    checks: tuple[BioChemistryCheck, ...] = field(default_factory=tuple)


class TelemetryTrendBioGatePattern:
    """Reusable TelemetryIngest -> TrendAnalyze -> BioSafetyGate pattern for body chemistry."""

    SUPPORTED_MODES = ("monitoring", "hydration", "metabolic_panel")

    def normalize_mode(self, mode: str) -> str:
        norm = mode.strip().lower().replace("-", "_").replace(" ", "_")
        if norm not in self.SUPPORTED_MODES:
            raise ValueError(
                f"Unsupported mode '{mode}'. Expected one of {self.SUPPORTED_MODES}."
            )
        return norm

    def analyze(
        self, brief: ChemistryReadingBrief, mode: str
    ) -> tuple[float | None, str, list[BioChemistryCheck]]:
        checks: list[BioChemistryCheck] = []
        subject = " ".join(brief.subject_label.split()).strip()
        marker = " ".join(brief.marker_name.split()).strip().lower()
        unit = " ".join(brief.unit.split()).strip() or "unit"

        if brief.min_target > brief.max_target:
            raise ValueError("min_target cannot exceed max_target")
        if brief.critical_low is not None and brief.critical_low > brief.min_target:
            raise ValueError("critical_low cannot exceed min_target")
        if brief.critical_high is not None and brief.critical_high < brief.max_target:
            raise ValueError("critical_high cannot be less than max_target")

        if brief.critical_low is not None and brief.current_value < brief.critical_low:
            checks.append(
                BioChemistryCheck(
                    code="CRITICAL_LOW_VALUE",
                    severity="blocking",
                    message=(
                        (
                    f"{marker} ({brief.current_value:g} {unit}) is below "
                    f"critical threshold ({brief.critical_low:g})."
                )
                    ),
                )
            )
        elif brief.critical_high is not None and brief.current_value > brief.critical_high:
            checks.append(
                BioChemistryCheck(
                    code="CRITICAL_HIGH_VALUE",
                    severity="blocking",
                    message=(
                        (
                    f"{marker} ({brief.current_value:g} {unit}) exceeds "
                    f"critical threshold ({brief.critical_high:g})."
                )
                    ),
                )
            )
        elif brief.current_value < brief.min_target or brief.current_value > brief.max_target:
            checks.append(
                BioChemistryCheck(
                    code="OUT_OF_TARGET_RANGE",
                    severity="warning",
                    message=(
                        (
                    f"{marker} ({brief.current_value:g} {unit}) is outside "
                    f"target band [{brief.min_target:g}, {brief.max_target:g}]."
                )
                    ),
                )
            )

        delta: float | None = None
        if brief.previous_value is not None:
            delta = round(brief.current_value - brief.previous_value, 4)
            band_span = max(brief.max_target - brief.min_target, 1e-6)
            if abs(delta) > band_span:
                checks.append(
                    BioChemistryCheck(
                        code="SHARP_SHIFT_DETECTED",
                        severity="warning",
                        message=(
                            f"Shift of {delta:+g} {unit} exceeds target band span ({band_span:g})."
                        ),
                    )
                )

        delta_str = f"{delta:+g} {unit}" if delta is not None else "n/a"
        summary = (
            f"[{mode.upper()}] Subject: {subject} | Marker: {marker} | "
            f"Value: {brief.current_value:g} {unit} | Target: [{brief.min_target:g}, {brief.max_target:g}] | "
            f"Delta: {delta_str} | Informational tracking only."
        )
        return delta, summary, checks

    def gate(
        self, checks: list[BioChemistryCheck]
    ) -> tuple[str, str, list[BioChemistryCheck]]:
        items = list(checks)
        if any(c.severity == "blocking" for c in items):
            return ("blocked", "ESCALATE_CLINICAL_CHECK", items)
        if items:
            return ("needs_review", "MONITOR_TREND", items)
        return ("ready", "APPROVE_BASELINE", items)


class BodyChemistryAgent:
    """Standalone specialist agent for tracking body chemistry markers, trends, and safety gates."""

    name: str = "body_chemistry_agent"

    def __init__(
        self, pattern: TelemetryTrendBioGatePattern | None = None
    ) -> None:
        self.pattern = pattern or TelemetryTrendBioGatePattern()

    def run(self, brief: ChemistryReadingBrief) -> ChemistryTrackPackage:
        if not brief.subject_label or not brief.subject_label.strip():
            raise ValueError("subject_label cannot be empty")
        if not brief.marker_name or not brief.marker_name.strip():
            raise ValueError("marker_name cannot be empty")

        mode = self.pattern.normalize_mode(brief.mode)
        delta, summary, raw_checks = self.pattern.analyze(brief, mode)
        status, decision, all_checks = self.pattern.gate(raw_checks)

        return ChemistryTrackPackage(
            status=status,
            decision=decision,
            mode=mode,
            marker_name=brief.marker_name.strip().lower(),
            delta_from_prev=delta,
            track_summary=summary,
            checks=tuple(all_checks),
        )
