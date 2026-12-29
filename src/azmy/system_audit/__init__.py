"""Lazy public system_audit API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "BottleneckDetector": "azmy.backbone_real.system_audit.bottleneck_detector",
    "CrossModuleProfiler": "azmy.backbone_real.system_audit.cross_module_profiler",
    "UnifiedReportGenerator": "azmy.backbone_real.system_audit.unified_report_generator",
    "WorkloadGenerator": "azmy.backbone_real.system_audit.workload_generator",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
