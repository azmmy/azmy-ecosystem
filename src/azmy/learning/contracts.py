"""Contracts for azmy.learning."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class LearningStatus:
    available: bool
    mode: str
    reason: str | None = None


@dataclass(frozen=True)
class LearningResponse:
    ok: bool
    patterns: list[Any] = field(default_factory=list)
    error: str | None = None
