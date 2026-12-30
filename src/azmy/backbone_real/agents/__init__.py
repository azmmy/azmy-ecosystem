"""الوكلاء — أغلفة رقيقة تدير المكوّنات الموجودة."""
from importlib import import_module as _import_module

_LAZY_EXPORTS = {
    "BaseAgent": (".base", "BaseAgent"),
    "AgentMemory": (".base", "AgentMemory"),
    "AgentStep": (".base", "AgentStep"),
    "AgentDecision": (".base", "AgentDecision"),
    "TestSelectorAgent": (".selection.test_selector", "TestSelectorAgent"),
    "HealthMonitorAgent": (".monitoring", "HealthMonitorAgent"),
    "SafetyValidator": (".monitoring", "SafetyValidator"),
    "SpecialistSelectorAgent": (
        ".selection.specialist_selector",
        "SpecialistSelectorAgent",
    ),
    "InputSplitter": (".ingest.input_splitter", "InputSplitter"),
    "ClassifierAgent": (".analysis.classifier_agent", "ClassifierAgent"),
    "TaskReaderAgent": (".analysis.task_reader_agent", "TaskReaderAgent"),
}

__all__ = list(_LAZY_EXPORTS.keys())


def __getattr__(name: str):
    target = _LAZY_EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    mod = _import_module(target[0], package=__name__)
    value = getattr(mod, target[1])
    globals()[name] = value
    return value
