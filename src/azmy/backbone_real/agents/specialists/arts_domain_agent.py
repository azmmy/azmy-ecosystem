from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ArtProjectBrief:
    title: str
    concept: str
    medium: str = "visual_art"  # "visual_art" | "animation" | "performance"
    style_guide: str | None = None
    deliverables: tuple[str, ...] = field(default_factory=tuple)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ArtCheck:
    code: str
    severity: str
    message: str


@dataclass(frozen=True)
class ArtPackage:
    status: str
    decision: str
    medium: str
    direction_brief: str
    checks: tuple[ArtCheck, ...] = field(default_factory=tuple)


class ConceptCraftArtGatePattern:
    """Reusable Concept -> Craft -> ArtGate pattern for visual, animation, and performance arts."""

    SUPPORTED_MEDIA = ("visual_art", "animation", "performance")

    def normalize_medium(self, medium: str) -> str:
        norm = medium.strip().lower().replace("-", "_").replace(" ", "_")
        if norm not in self.SUPPORTED_MEDIA:
            raise ValueError(
                f"Unsupported medium '{medium}'. Expected one of {self.SUPPORTED_MEDIA}."
            )
        return norm

    def direct(
        self, brief: ArtProjectBrief, medium: str
    ) -> tuple[str, list[ArtCheck]]:
        checks: list[ArtCheck] = []
        title = " ".join(brief.title.split()).strip()
        concept = " ".join(brief.concept.split()).strip()
        guide = (brief.style_guide or "").strip()

        if not guide:
            checks.append(
                ArtCheck(
                    code="MISSING_STYLE_GUIDE",
                    severity="warning",
                    message="Style guide or visual reference anchor is missing.",
                )
            )
            guide = "unspecified reference"

        clean_deliverables = [
            " ".join(d.split()).strip() for d in brief.deliverables if d and d.strip()
        ]
        if not clean_deliverables:
            checks.append(
                ArtCheck(
                    code="MISSING_DELIVERABLES",
                    severity="blocking",
                    message="At least one concrete artistic deliverable is required.",
                )
            )

        deliv_str = ", ".join(clean_deliverables) if clean_deliverables else "none"
        direction = (
            f"[{medium.upper()}] Title: {title} | Concept: {concept} | "
            f"StyleGuide: {guide} | Deliverables: {deliv_str}"
        )
        return direction, checks

    def gate(self, checks: list[ArtCheck]) -> tuple[str, str, list[ArtCheck]]:
        items = list(checks)
        if any(c.severity == "blocking" for c in items):
            return ("blocked", "HOLD_PRODUCTION", items)
        if items:
            return ("needs_review", "REFINE_DIRECTION", items)
        return ("ready", "APPROVE_ART_BRIEF", items)


class ArtsDomainAgent:
    """Standalone specialist agent for arts direction, storyboards, and creative production."""

    name: str = "arts_domain_agent"

    def __init__(self, pattern: ConceptCraftArtGatePattern | None = None) -> None:
        self.pattern = pattern or ConceptCraftArtGatePattern()

    def run(self, brief: ArtProjectBrief) -> ArtPackage:
        if not brief.title or not brief.title.strip():
            raise ValueError("title cannot be empty")
        if not brief.concept or not brief.concept.strip():
            raise ValueError("concept cannot be empty")

        medium = self.pattern.normalize_medium(brief.medium)
        direction, raw_checks = self.pattern.direct(brief, medium)
        status, decision, all_checks = self.pattern.gate(raw_checks)

        return ArtPackage(
            status=status,
            decision=decision,
            medium=medium,
            direction_brief=direction,
            checks=tuple(all_checks),
        )
