"""SpecialistRef — مرجع تصريحي لوكيل مختص قابل للعزل عبر subprocess."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict


@dataclass(frozen=True)
class SpecialistRef:
    """مرجع تصريحي لوكيل مختص قابل للاستيراد والعزل.
    
    يسمح لـ SystemManager بتنفيذ المتخصص في subprocess معزول عبر run_sandboxed،
    مما يوفر تصفية البيئة وحدود الموارد.
    
    Attributes:
        module: مسار الوحدة الكامل (مثل "backbone_agents.agents.specialists.vision_agent")
        class_name: اسم الصنف (مثل "VisionAgent")
        method: اسم الدالة (افتراضي: "process")
        task: المهمة الافتراضية (افتراضي: "analyze")
    
    Example:
        ref = SpecialistRef(
            module="backbone_agents.agents.specialists.vision_agent",
            class_name="VisionAgent",
            method="process",
            task="analyze"
        )
        # يمكن الآن تنفيذه في subprocess معزول
    """
    module: str
    class_name: str
    method: str = "process"
    task: str = "analyze"
    
    def __post_init__(self) -> None:
        if not self.module or not isinstance(self.module, str):
            raise ValueError("module must be a non-empty string")
        if not self.class_name or not isinstance(self.class_name, str):
            raise ValueError("class_name must be a non-empty string")
        if not self.method or not isinstance(self.method, str):
            raise ValueError("method must be a non-empty string")
        if not self.task or not isinstance(self.task, str):
            raise ValueError("task must be a non-empty string")
    
    def to_dict(self) -> Dict[str, str]:
        """تحويل إلى قاموس للتسلسل."""
        return {
            "module": self.module,
            "class_name": self.class_name,
            "method": self.method,
            "task": self.task,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, str]) -> SpecialistRef:
        """إنشاء من قاموس."""
        return cls(
            module=data["module"],
            class_name=data["class_name"],
            method=data.get("method", "process"),
            task=data.get("task", "analyze"),
        )
