"""Lazy public performance_profiling API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "FunctionProfiler": "azmy.backbone_real.performance_profiling.function_profiler",
    "MemoryProfiler": "azmy.backbone_real.performance_profiling.memory_profiler",
    "PerformanceReport": "azmy.backbone_real.performance_profiling.performance_report",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
