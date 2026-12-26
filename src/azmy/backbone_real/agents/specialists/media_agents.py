"""وكلاء مختصون (Video, Audio, Vision, PDF) مبنيون فوق BaseAgent."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from ..base import BaseAgent


class _BaseSpecialist(BaseAgent):
    """قاعدة مشتركة للوكلاء المختصين لتوحيد تسجيل الخطوات والقرارات."""

    domain: str = "specialist"

    def process(self, item: Any, task: str = "analyze") -> Dict[str, Any]:
        """تنفيذ متزامن مباشر للاستخدام السريع مع المنتقيات والاختبارات."""
        self.add_step("process", f"{self.name} handling task='{task}' for item={item}")
        target = str(item)
        ext = Path(target).suffix.lower() if isinstance(item, (str, Path)) else ""
        self.make_decision(
            "processed",
            f"{self.name} completed '{task}' on {self.domain} input",
            confidence=0.95,
            domain=self.domain,
            task=task,
            extension=ext,
        )
        return {
            "agent": self.name,
            "domain": self.domain,
            "task": task,
            "input": item,
            "extension": ext,
            "status": "ok",
        }

    async def run(self, input_data: Any) -> Dict[str, Any]:
        if isinstance(input_data, dict):
            return self.process(
                input_data.get("item"),
                task=str(input_data.get("task", "analyze")),
            )
        return self.process(input_data)


class VideoAgent(_BaseSpecialist):
    """وكيل مختص بمعالجة مدخلات الفيديو."""

    domain = "video"

    def __init__(self) -> None:
        super().__init__(name="VideoAgent")


class AudioAgent(_BaseSpecialist):
    """وكيل مختص بمعالجة مدخلات الصوت."""

    domain = "audio"

    def __init__(self) -> None:
        super().__init__(name="AudioAgent")


class VisionAgent(_BaseSpecialist):
    """وكيل مختص بمعالجة الصور والرؤية."""

    domain = "vision"

    def __init__(self) -> None:
        super().__init__(name="VisionAgent")


class PDFAgent(_BaseSpecialist):
    """وكيل مختص بمعالجة مستندات PDF."""

    domain = "pdf"

    def __init__(self) -> None:
        super().__init__(name="PDFAgent")
