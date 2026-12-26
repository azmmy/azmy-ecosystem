"""النمط الدفاعي — وكلاء واختبارات للمجال العسكري/التكتيكي (مُحسَّن)."""
from __future__ import annotations
from typing import Any, Dict
from .base_domain import BaseDomainAgent


class ThermalSensorAgent(BaseDomainAgent):
    """وكيل تحليل المستشعرات الحرارية."""
    domain = "defense"
    default_task = "detect_anomalies"

    def _build_result(self, item: Any, task: str, **kwargs: Any) -> Dict[str, Any]:
        return {
            "input": item,
            "anomalies_detected": 0,
            "temperature_range": {"min": 18.5, "max": 42.3},
        }


class TacticalAnalysisAgent(BaseDomainAgent):
    """وكيل التحليل التكتيكي."""
    domain = "defense"
    default_task = "evaluate"

    def _build_result(self, item: Any, task: str, **kwargs: Any) -> Dict[str, Any]:
        return {
            "input": item,
            "threat_level": "low",
            "recommendations": ["Maintain current position"],
        }
