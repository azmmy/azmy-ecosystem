from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class DigestRequest:
    text: str
    max_items: int = 3
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class DigestResult:
    summary: str
    item_count: int
    status: str = "ok"


class DigestAgent:
    """Isolated specialist agent producing concise structured digests from plain text."""

    name: str = "digest_agent"

    def __init__(self, max_items: int = 3) -> None:
        if max_items < 1:
            raise ValueError("max_items must be at least 1")
        self.max_items = max_items

    def run(self, request: DigestRequest | str) -> DigestResult:
        if isinstance(request, str):
            req = DigestRequest(text=request, max_items=self.max_items)
        else:
            req = request

        cleaned = " ".join(req.text.split()).strip()
        if not cleaned:
            raise ValueError("Digest input text cannot be empty")

        limit = min(max(1, req.max_items), self.max_items)
        parts = [p.strip() for p in cleaned.split(".") if p.strip()][:limit]
        summary = ". ".join(parts) if parts else cleaned
        return DigestResult(summary=summary, item_count=len(parts) or 1, status="ok")
