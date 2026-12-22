"""Contracts for azmy.llm_integration — wraps backbone llm_integration."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class LLMRequest:
    """Request to LLMOrchestrator.query.

    ``task_description`` maps to a key explicitly allowed by
    backbone's ``PromptGuard.ALLOWED_DATA_TYPES``.

    ``context_extras`` entries are prefixed with ``context_`` (also
    allowed by PromptGuard) to pass additional structured context.

    ``agent_id`` is passed as the first argument to
    ``LLMOrchestrator.query`` (used for rate limiting).
    """

    task_description: str
    context_extras: dict[str, Any] = field(default_factory=dict)
    agent_id: str = "default"

    def to_prompt_data(self) -> dict[str, Any]:
        data: dict[str, Any] = {"task_description": self.task_description}
        for k, v in self.context_extras.items():
            prefixed = k if k.startswith("context_") else f"context_{k}"
            data[prefixed] = v
        return data


@dataclass
class LLMResponse:
    """Response from LLMIntegrationAdapter.query."""

    ok: bool
    text: str | None = None
    error: str | None = None
