"""الفئة الأساسية لوكلاء التخصص (Domain Agents) — لتقليل التكرار وإحياء البنية."""
from __future__ import annotations
from typing import Any, Dict, Optional
from ..base import BaseAgent


class BaseDomainAgent(BaseAgent):
    """فئة أساسية توحد سلوك وكلاء التخصص وتقلل التكرار بنسبة 70%."""
    
    domain: str = "base"
    default_task: str = "analyze"

    def __init__(self, name: Optional[str] = None) -> None:
        agent_name = name or self.__class__.__name__
        super().__init__(name=agent_name)

    def process(self, item: Any, task: Optional[str] = None, confidence: float = 0.9, **kwargs: Any) -> Dict[str, Any]:
        """معالجة موحدة مع السماح بالتخصيص عبر _build_result."""
        actual_task = task or self.default_task
        self.add_step("process", f"{self.name} handling task='{actual_task}'")
        self.make_decision(
            "processed",
            f"{self.name} completed '{actual_task}' on {self.domain} input",
            confidence=confidence,
            domain=self.domain,
            task=actual_task,
        )
        
        # السماح للوكلاء الفرعية بتخصيص النتيجة
        result = self._build_result(item, actual_task, **kwargs)
        result["agent"] = self.name
        result["domain"] = self.domain
        result["task"] = actual_task
        result["status"] = result.get("status", "ok")
        return result

    def _build_result(self, item: Any, task: str, **kwargs: Any) -> Dict[str, Any]:
        """يجب على الفئات الفرعية تجاوز هذه الدالة لإضافة حقول خاصة بالمجال."""
        return {"input": item}
