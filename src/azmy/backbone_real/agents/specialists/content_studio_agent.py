from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ContentBrief:
    topic: str
    raw_text: str
    max_chars: int = 280
    channel: str = "general"
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ContentCheck:
    code: str
    severity: str
    message: str


@dataclass(frozen=True)
class ContentPackage:
    status: str
    decision: str
    channel: str
    draft: str
    refined_text: str
    char_count: int
    checks: tuple[ContentCheck, ...] = field(default_factory=tuple)


class DraftRefineGatePattern:
    """Reusable Draft -> Refine -> PublishGate pattern for structured content workflows."""

    def draft(self, brief: ContentBrief) -> str:
        normalized_topic = " ".join(brief.topic.split()).strip()
        normalized_body = " ".join(brief.raw_text.split()).strip()
        return f"[{normalized_topic}] {normalized_body}"

    def refine(self, draft_text: str, max_chars: int) -> tuple[str, list[ContentCheck]]:
        checks: list[ContentCheck] = []
        refined = draft_text.strip()

        if len(refined) > max_chars:
            checks.append(
                ContentCheck(
                    code="LENGTH_EXCEEDED",
                    severity="blocking",
                    message=f"Content length ({len(refined)}) exceeds max_chars ({max_chars}).",
                )
            )
            refined = refined[:max_chars].rstrip()

        if len(refined) < 20:
            checks.append(
                ContentCheck(
                    code="SHORT_CONTENT",
                    severity="warning",
                    message="Refined content is shorter than recommended minimum (20 chars).",
                )
            )

        return refined, checks

    def gate(self, checks: list[ContentCheck]) -> tuple[str, str]:
        if any(item.severity == "blocking" for item in checks):
            return ("blocked", "HOLD_PUBLISH")
        if checks:
            return ("needs_review", "REVIEW_BEFORE_PUBLISH")
        return ("ready", "APPROVE_PUBLISH")


class ContentStudioAgent:
    """Standalone specialist agent running Draft -> Refine -> PublishGate on a content brief."""

    name: str = "content_studio_agent"

    def __init__(self, pattern: DraftRefineGatePattern | None = None) -> None:
        self.pattern = pattern or DraftRefineGatePattern()

    def run(self, brief: ContentBrief | str) -> ContentPackage:
        req = (
            ContentBrief(topic="Untitled", raw_text=brief)
            if isinstance(brief, str)
            else brief
        )
        if not req.topic or not req.topic.strip():
            raise ValueError("topic cannot be empty")
        if not req.raw_text or not req.raw_text.strip():
            raise ValueError("raw_text cannot be empty")
        if req.max_chars < 10:
            raise ValueError("max_chars must be at least 10")

        draft_text = self.pattern.draft(req)
        refined_text, checks = self.pattern.refine(draft_text, req.max_chars)
        status, decision = self.pattern.gate(checks)

        return ContentPackage(
            status=status,
            decision=decision,
            channel=req.channel,
            draft=draft_text,
            refined_text=refined_text,
            char_count=len(refined_text),
            checks=tuple(checks),
        )
