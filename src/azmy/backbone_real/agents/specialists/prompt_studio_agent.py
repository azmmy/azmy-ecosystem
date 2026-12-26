from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class PromptSpec:
    goal: str
    track: str = "design"  # "design" | "report" | "book" | "story"
    style: str | None = None
    audience: str = "general"
    aspect_ratio: str | None = None
    required_elements: tuple[str, ...] = field(default_factory=tuple)
    forbidden_terms: tuple[str, ...] = field(default_factory=tuple)
    character_anchor: str | None = None
    max_chars: int = 1200
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class PromptCheck:
    code: str
    severity: str
    message: str


@dataclass(frozen=True)
class PromptPackage:
    status: str
    decision: str
    track: str
    prompt_text: str
    char_count: int
    checks: tuple[PromptCheck, ...] = field(default_factory=tuple)


class SpecCraftGatePattern:
    """Reusable Spec -> Craft -> PromptGate pattern for design, report, book, and story prompts."""

    SUPPORTED_TRACKS = ("design", "report", "book", "story")

    def normalize_track(self, track: str) -> str:
        norm = track.strip().lower().replace("-", "_").replace(" ", "_")
        if norm not in self.SUPPORTED_TRACKS:
            raise ValueError(
                f"Unsupported track '{track}'. Expected one of {self.SUPPORTED_TRACKS}."
            )
        return norm

    def craft(self, spec: PromptSpec, track: str) -> tuple[str, list[PromptCheck]]:
        checks: list[PromptCheck] = []
        goal = " ".join(spec.goal.split()).strip()
        audience = " ".join(spec.audience.split()).strip() or "general"
        style = (spec.style or "").strip()

        if not style:
            checks.append(
                PromptCheck(
                    code="MISSING_STYLE",
                    severity="warning",
                    message="Style or tone is not specified; prompt quality may vary.",
                )
            )
            style = "clear and structured"

        lines: list[str] = [
            f"[TRACK: {track.upper()}]",
            f"Objective: {goal}",
            f"Audience: {audience}",
            f"Style/Tone: {style}",
        ]

        if track == "design":
            ratio = (spec.aspect_ratio or "").strip()
            if not ratio:
                checks.append(
                    PromptCheck(
                        code="MISSING_ASPECT_RATIO",
                        severity="warning",
                        message="Aspect ratio is not specified for design prompt.",
                    )
                )
                ratio = "16:9"
            lines.append(f"Framing/Ratio: {ratio}")
            lines.append("Composition: balanced hierarchy, controlled lighting, cohesive palette.")
        elif track == "report":
            lines.append(
                "Structure: executive summary, methodology, key findings, risks, and recommendations."
            )
            lines.append("Evidence rule: separate verified facts from estimates and assumptions.")
        elif track == "book":
            lines.append(
                "Structure: progressive chapters, clear learning objectives, practical examples, and chapter recap."
            )
            lines.append("Continuity: keep terminology and pedagogical progression consistent.")
        elif track == "story":
            anchor = (spec.character_anchor or "").strip()
            if not anchor:
                checks.append(
                    PromptCheck(
                        code="MISSING_CHARACTER_ANCHOR",
                        severity="warning",
                        message="Character anchor is missing for story/novel prompt consistency.",
                    )
                )
            else:
                lines.append(f"Character Anchor: {anchor}")
            lines.append("Narrative: establish setting, conflict, character motivation, scene beats, and dialogue.")

        if spec.required_elements:
            cleaned_req = [item.strip() for item in spec.required_elements if item and item.strip()]
            if cleaned_req:
                lines.append("Must Include: " + "; ".join(cleaned_req))

        if spec.forbidden_terms:
            cleaned_forb = [term.strip() for term in spec.forbidden_terms if term and term.strip()]
            if cleaned_forb:
                lines.append("Avoid: " + ", ".join(cleaned_forb))

        return "\n".join(lines), checks

    def gate(
        self,
        prompt_text: str,
        spec: PromptSpec,
        craft_checks: list[PromptCheck],
    ) -> tuple[str, str, str, list[PromptCheck]]:
        checks = list(craft_checks)
        final_prompt = prompt_text.strip()
        lower_prompt = final_prompt.lower()

        for term in spec.forbidden_terms:
            clean_term = term.strip()
            if clean_term and clean_term.lower() in lower_prompt:
                checks.append(
                    PromptCheck(
                        code="FORBIDDEN_TERM_PRESENT",
                        severity="blocking",
                        message=f"Generated prompt contains forbidden term '{clean_term}'.",
                    )
                )

        if len(final_prompt) > spec.max_chars:
            checks.append(
                PromptCheck(
                    code="PROMPT_TOO_LONG",
                    severity="blocking",
                    message=f"Prompt length ({len(final_prompt)}) exceeds max_chars ({spec.max_chars}).",
                )
            )
            final_prompt = final_prompt[: spec.max_chars].rstrip()

        if any(c.severity == "blocking" for c in checks):
            return ("blocked", "HOLD_PROMPT", final_prompt, checks)
        if checks:
            return ("needs_review", "REFINE_PROMPT", final_prompt, checks)
        return ("ready", "APPROVE_PROMPT", final_prompt, checks)


class PromptStudioAgent:
    """Standalone specialist agent crafting prompts for design, reports, books, and stories/novels."""

    name: str = "prompt_studio_agent"

    def __init__(self, pattern: SpecCraftGatePattern | None = None) -> None:
        self.pattern = pattern or SpecCraftGatePattern()

    def run(self, spec: PromptSpec) -> PromptPackage:
        if not spec.goal or not spec.goal.strip():
            raise ValueError("goal cannot be empty")
        if spec.max_chars < 40:
            raise ValueError("max_chars must be at least 40")

        track = self.pattern.normalize_track(spec.track)
        draft_prompt, craft_checks = self.pattern.craft(spec, track)
        status, decision, final_prompt, all_checks = self.pattern.gate(
            prompt_text=draft_prompt,
            spec=spec,
            craft_checks=craft_checks,
        )

        return PromptPackage(
            status=status,
            decision=decision,
            track=track,
            prompt_text=final_prompt,
            char_count=len(final_prompt),
            checks=tuple(all_checks),
        )
