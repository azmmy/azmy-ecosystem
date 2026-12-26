"""Contracts for the azmy reverse engine adapter layer."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

SUPPORTED_REVERSE_ENGINE_MODULES: tuple[str, ...] = (
    "dependency_analyzer",
    "reverse_engine",
    "scope_extractor",
)


@dataclass(frozen=True)
class ReverseEngineRequest:
    """Input payload for resolving or running a backbone reverse engine module."""

    module_name: str
    payload: dict[str, Any] = field(default_factory=dict)
    options: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ReverseEngineResult:
    """Result returned by ReverseEngineAdapter operations."""

    ok: bool
    module_name: str
    output: Any = None
    error: str | None = None
