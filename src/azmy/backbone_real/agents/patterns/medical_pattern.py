"""النمط الطبي — وكلاء واختبارات للمجال الطبي (مُحسَّن باستخدام BaseDomainAgent)."""
from __future__ import annotations
from typing import Any, Dict
from .base_domain import BaseDomainAgent
from .specialist_ref import SpecialistRef


class XRayAgent(BaseDomainAgent):
    """وكيل تحليل الأشعة السينية."""
    domain = "medical"
    default_task = "analyze"

    def _build_result(self, item: Any, task: str, **kwargs: Any) -> Dict[str, Any]:
        return {
            "input": item,
            "findings": "No abnormalities detected",
        }


class LabResultAgent(BaseDomainAgent):
    """وكيل تحليل نتائج المختبر."""
    domain = "medical"
    default_task = "analyze"

    def _build_result(self, item: Any, task: str, **kwargs: Any) -> Dict[str, Any]:
        return {
            "input": item,
            "values": {"hemoglobin": 14.2, "glucose": 95},
        }


# ============================================
# خرائط المراجع الكسولة (Lazy References)
# تُستخدم في PatternRegistry/TatternSelector دون تحميل الوكلاء في الذاكرة
# ============================================

_MODULE = "backbone_agents.agents.patterns.medical_pattern"

MEDICAL_SPECIALISTS = {
    ("image", "analyze"): (
        "XRayAgent",
        SpecialistRef(module=_MODULE, class_name="XRayAgent", method="process", task="analyze"),
    ),
    ("text", "analyze"): (
        "LabResultAgent",
        SpecialistRef(module=_MODULE, class_name="LabResultAgent", method="process", task="analyze"),
    ),
}

__all__ = ["XRayAgent", "LabResultAgent", "MEDICAL_SPECIALISTS"]
