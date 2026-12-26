"""CodeAgent — وكيل مختص بمعالجة مدخلات الشيفرات البرمجية ضمن نطاق الباترن."""
from __future__ import annotations

from typing import Any, Dict

from ..base import BaseAgent


class CodeAgent(BaseAgent):
    """ينفّذ مهام التحليل أو المراجعة على مدخلات الكود ضمن باترن المجال الخاص به."""

    def __init__(self, name: str = "CodeAgent") -> None:
        super().__init__(name=name)

    def process(self, payload: Any, task: str = "analyze") -> Dict[str, Any]:
        self.add_step("process_code", f"Running task='{task}' on code payload")
        content = payload if isinstance(payload, str) else str(payload)
        lines_count = len(content.splitlines()) if content else 0
        result = {
            "agent": self.name,
            "task": task,
            "lines_count": lines_count,
            "summary": f"{self.name} processed {lines_count} line(s) for task '{task}'",
        }
        self.make_decision("code_processed", result["summary"], confidence=1.0, lines_count=lines_count)
        return result
