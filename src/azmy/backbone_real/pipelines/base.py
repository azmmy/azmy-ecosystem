"""الفئة الأساسية للأنابيب."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any


@dataclass
class PipelineResult:
    """نتيجة تنفيذ أنبوب."""
    success: bool
    data: Any = None
    error: str = ""
    duration_ms: float = 0.0


class BasePipeline:
    """فئة أساسية لجميع الأنابيب."""
    
    @classmethod
    def run(cls, **kwargs) -> PipelineResult:
        """تنفيذ الأنبوب — يجب تطبيقه في الفئات الفرعية."""
        raise NotImplementedError("يجب تطبيق run() في الفئات الفرعية")
