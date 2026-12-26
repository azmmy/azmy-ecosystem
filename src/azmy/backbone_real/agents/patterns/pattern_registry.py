"""سجل الباترنز — يربط المجال بالوكلاء المختصين والأنابيب والاختبارات."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Union
from .specialist_ref import SpecialistRef

from ..base import BaseAgent


@dataclass
class PatternSpec:
    """تعريف حزمة مجال مستقلة (Pattern)."""

    name: str
    input_types: List[str] = field(default_factory=list)
    tasks: List[str] = field(default_factory=list)
    specialists: Dict[tuple, tuple[str, Union[Callable[..., Any], SpecialistRef]]] = field(default_factory=dict)
    pipelines: List[str] = field(default_factory=list)
    tests: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


class PatternRegistry(BaseAgent):
    """يدير تسجيل والبحث عن الباترنز المستقلة دون تشغيل حزم خارج السياق."""

    def __init__(self) -> None:
        super().__init__(name="PatternRegistry")
        self._patterns: Dict[str, PatternSpec] = {}

    def register_pattern(self, pattern: PatternSpec) -> None:
        """تسجيل باترن جديد أو تحديث باترن قائم."""
        self.add_step("register_pattern", f"Registering pattern '{pattern.name}'")
        self._patterns[pattern.name] = pattern
        self.make_decision(
            "pattern_registered",
            f"Pattern '{pattern.name}' registered with {len(pattern.specialists)} specialists",
            confidence=1.0,
            pattern=pattern.name,
            tests_count=len(pattern.tests),
        )

    def get_pattern(self, name: str) -> Optional[PatternSpec]:
        """استرجاع تعريف باترن بالاسم."""
        self.add_step("get_pattern", f"Fetching pattern '{name}'")
        spec = self._patterns.get(name)
        if spec:
            self.make_decision("pattern_found", f"Found pattern '{name}'", confidence=1.0)
        else:
            self.make_decision("pattern_not_found", f"Pattern '{name}' not found", confidence=1.0)
        return spec

    def list_patterns(self) -> List[str]:
        """إرجاع أسماء الباترنز المسجلة."""
        return list(self._patterns.keys())
