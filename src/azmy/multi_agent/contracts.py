"""Contracts for the azmy multi_agent adapter layer."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

SUPPORTED_MULTI_AGENT_MODULES: tuple[str, ...] = (
    "archetypes",
    "bus",
    "chunking",
    "consensus",
    "coordinator",
    "decomposer",
    "event_log",
    "negotiation",
    "resilience",
    "sanitizer",
)


@dataclass(frozen=True)
class MultiAgentRequest:
    """Input payload for resolving or running a backbone multi_agent module."""

    module_name: str
    payload: dict[str, Any] = field(default_factory=dict)
    options: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class MultiAgentResult:
    """Result returned by MultiAgentAdapter operations."""

    ok: bool
    module_name: str
    output: Any = None
    error: str | None = None
