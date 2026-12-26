"""الفئة الأساسية لأنماط البوابات (Gate Patterns) — لتقليل التكرار وتوحيد المنطق."""
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Tuple


@dataclass(frozen=True)
class BaseCheck:
    """الفئة الأساسية لفحوصات السلامة/الامتثال."""
    code: str
    severity: str  # "blocking", "warning", "info"
    message: str


class BaseGatePattern(ABC):
    """الفئة الأساسية لأنماط البوابات — توحد البنية وتقلل التكرار."""
    
    SUPPORTED_MODES: Tuple[str, ...] = ()

    def normalize_mode(self, mode: str) -> str:
        """توحيد اسم الوضع مع الأوضاع المدعومة (منطق موحد)."""
        norm = mode.strip().lower().replace("-", "_").replace(" ", "_")
        if norm not in self.SUPPORTED_MODES:
            raise ValueError(
                f"Unsupported mode '{mode}'. Expected one of {self.SUPPORTED_MODES}."
            )
        return norm

    def gate(self, checks: List[BaseCheck]) -> Tuple[str, str, List[BaseCheck]]:
        """منطق بوابة موحد: فحص الحظر -> المراجعة -> الجاهزية."""
        items = list(checks)
        if any(c.severity == "blocking" for c in items):
            return ("blocked", "ESCALATE_OR_HOLD", items)
        if items:
            return ("needs_review", "REVIEW_REQUIRED", items)
        return ("ready", "APPROVED", items)

    @abstractmethod
    def build(self, brief: Any, mode: str) -> Tuple[str, List[BaseCheck]]:
        """يجب على الفئات الفرعية تنفيذ منطق البناء الخاص بالمجال."""
        pass
