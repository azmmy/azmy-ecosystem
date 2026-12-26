"""Base Pattern — الفئة الأساسية لكل أنماط التنفيذ."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class PatternResult:
    """نتيجة تنفيذ نمط."""
    success: bool
    outputs: list[Any] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


class Pattern:
    """الفئة الأساسية — كل نمط يرثها."""

    name: str = "base"

    def execute(self, agents: list[Callable], input_data: Any = None) -> PatternResult:
        raise NotImplementedError
