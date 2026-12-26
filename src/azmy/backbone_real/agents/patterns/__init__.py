"""Lazy exports for patterns agents."""

from importlib import import_module
from typing import Any

_LAZY_EXPORTS: dict[str, tuple[str, str]] = {
    "PatternSpec": (".pattern_registry", "PatternSpec"),
    "PatternRegistry": (".pattern_registry", "PatternRegistry"),
    "PatternSelector": (".pattern_selector", "PatternSelector"),
    "auto_create_pattern": (".auto_scaffold", "auto_create_pattern"),
    "build_auto_specialist_class": (".auto_scaffold", "build_auto_specialist_class"),
    "write_specialist_module": (".auto_scaffold", "write_specialist_module"),
    "XRayAgent": (".medical_pattern", "XRayAgent"),
    "LabResultAgent": (".medical_pattern", "LabResultAgent"),
    "ThermalSensorAgent": (".defense_pattern", "ThermalSensorAgent"),
    "TacticalAnalysisAgent": (".defense_pattern", "TacticalAnalysisAgent"),
    "CurriculumAgent": (".education_pattern", "CurriculumAgent"),
    "AssessmentAgent": (".education_pattern", "AssessmentAgent"),
    "InvestmentAgent": (".financial_pattern", "InvestmentAgent"),
    "RiskAnalysisAgent": (".financial_pattern", "RiskAnalysisAgent"),
    "ContractAgent": (".legal_pattern", "ContractAgent"),
    "ComplianceAgent": (".legal_pattern", "ComplianceAgent"),
}

__all__ = list(_LAZY_EXPORTS.keys())


def __getattr__(name: str) -> Any:
    target = _LAZY_EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module_name, attr_name = target
    module = import_module(module_name, __package__)
    value = getattr(module, attr_name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted(set(globals().keys()) | set(__all__))



from .pattern_registry import PatternRegistry, PatternSpec
from .specialist_ref import SpecialistRef

def bootstrap_default_patterns(registry: PatternRegistry) -> None:
    """تسجيل الباترنز الافتراضية مع مراجع الوكلاء للتحميل الكسول (Lazy Loading)."""
    
    # 1. النمط الطبي
    registry.register_pattern(PatternSpec(
        name="medical_pattern",
        input_types=["text", "image"],
        tasks=["analyze", "diagnose"],
        specialists={
            ("image", "analyze"): ("XRayAgent", SpecialistRef(
                module="backbone_agents.agents.patterns.medical_pattern",
                class_name="XRayAgent", method="process", task="analyze"
            )),
            ("text", "analyze"): ("LabResultAgent", SpecialistRef(
                module="backbone_agents.agents.patterns.medical_pattern",
                class_name="LabResultAgent", method="process", task="analyze"
            )),
        }
    ))
    
    # 2. النمط الدفاعي
    registry.register_pattern(PatternSpec(
        name="defense_pattern",
        input_types=["text", "sensor_data"],
        tasks=["analyze", "evaluate"],
        specialists={
            ("sensor_data", "analyze"): ("ThermalSensorAgent", SpecialistRef(
                module="backbone_agents.agents.patterns.defense_pattern",
                class_name="ThermalSensorAgent", method="process", task="detect_anomalies"
            )),
            ("text", "evaluate"): ("TacticalAnalysisAgent", SpecialistRef(
                module="backbone_agents.agents.patterns.defense_pattern",
                class_name="TacticalAnalysisAgent", method="process", task="evaluate"
            )),
        }
    ))
    
    # يمكن إضافة التعليم، المال، والقانون بنفس النمط هنا...
