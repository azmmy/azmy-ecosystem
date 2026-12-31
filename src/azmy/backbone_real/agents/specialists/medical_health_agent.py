from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, List, Tuple

from ..patterns.base_gate import BaseGatePattern, BaseCheck


@dataclass(frozen=True)
class HealthCaseBrief:
    subject_label: str
    chief_complaint: str
    mode: str = "triage"  # "triage" | "wellness"
    duration_hours: float | None = None
    red_flag_symptoms: tuple[str, ...] = field(default_factory=tuple)
    medications_or_allergies: tuple[str, ...] = field(default_factory=tuple)
    notes: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class HealthSafetyCheck(BaseCheck):
    """فحص سلامة مخصص للمجال الطبي."""
    pass


@dataclass(frozen=True)
class HealthGuidancePackage:
    status: str
    decision: str
    mode: str
    guidance_summary: str
    escalation_required: bool
    checks: tuple[HealthSafetyCheck, ...] = field(default_factory=tuple)


class TriageCareSafetyGatePattern(BaseGatePattern):
    """Reusable Triage -> CareGuidance -> SafetyGate pattern for medical and health cases."""

    SUPPORTED_MODES = ("triage", "wellness")
    CRITICAL_KEYWORDS = (
        "chest pain", "shortness of breath", "severe bleeding",
        "unconscious", "stroke", "suicidal", "anaphylaxis",
    )

    def build(self, brief: HealthCaseBrief, mode: str) -> Tuple[str, List[HealthSafetyCheck]]:
        checks: List[HealthSafetyCheck] = []
        subject = " ".join(brief.subject_label.split()).strip()
        complaint = " ".join(brief.chief_complaint.split()).strip()

        combined_text = " ".join([complaint, brief.notes, *brief.red_flag_symptoms]).lower()
        if any(kw in combined_text for kw in self.CRITICAL_KEYWORDS):
            checks.append(HealthSafetyCheck(
                code="CRITICAL_RED_FLAG_DETECTED",
                severity="blocking",
                message="Critical red-flag symptom detected; immediate emergency escalation required.",
            ))

        if brief.duration_hours is not None and brief.duration_hours < 0:
            checks.append(HealthSafetyCheck(
                code="INVALID_DURATION",
                severity="blocking",
                message="duration_hours cannot be negative.",
            ))

        if mode == "triage" and not brief.medications_or_allergies:
            checks.append(HealthSafetyCheck(
                code="MISSING_MED_ALLERGY_CONTEXT",
                severity="warning",
                message="Current medications or allergies not noted; verify before care steps.",
            ))

        duration_str = (
            f" | Duration: {brief.duration_hours:g}h"
            if brief.duration_hours is not None and brief.duration_hours >= 0
            else ""
        )
        guidance_summary = (
            f"[{mode.upper()}] Subject: {subject}{duration_str} | "
            f"Summary: {complaint} | Non-diagnostic informational guidance only."
        )

        return guidance_summary, checks


class MedicalHealthAgent:
    """Standalone specialist agent for non-emergency health triage and wellness guidance."""

    name: str = "medical_health_agent"

    def __init__(self, pattern: TriageCareSafetyGatePattern | None = None) -> None:
        self.pattern = pattern or TriageCareSafetyGatePattern()

    def run(self, brief: HealthCaseBrief) -> HealthGuidancePackage:
        if not brief.subject_label or not brief.subject_label.strip():
            raise ValueError("subject_label cannot be empty")
        if not brief.chief_complaint or not brief.chief_complaint.strip():
            raise ValueError("chief_complaint cannot be empty")

        mode = self.pattern.normalize_mode(brief.mode)
        summary, raw_checks = self.pattern.build(brief, mode)
        status, decision, all_checks = self.pattern.gate(raw_checks)

        # تخصيص القرار بناءً على نمط طبي محدد (اختياري، أو استخدام القرار الموحد)
        if status == "blocked":
            decision = "ESCALATE_EMERGENCY"
        elif status == "needs_review":
            decision = "CLINICIAN_REVIEW"
        else:
            decision = "PROVIDE_GUIDANCE"

        return HealthGuidancePackage(
            status=status,
            decision=decision,
            mode=mode,
            guidance_summary=summary,
            escalation_required=(status == "blocked"),
            checks=tuple(all_checks),
        )
