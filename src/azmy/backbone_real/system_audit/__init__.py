"""
System Audit Module - التدقيق والأداء الشامل للنظام
"""
from __future__ import annotations

from importlib import import_module as _import_module

_LAZY_EXPORTS: dict[str, tuple[str, str | None]] = {
    "WorkloadGenerator": (".workload_generator", "WorkloadGenerator"),
    "CrossModuleProfiler": (".cross_module_profiler", "CrossModuleProfiler"),
    "BottleneckDetector": (".bottleneck_detector", "BottleneckDetector"),
    "UnifiedReportGenerator": (".unified_report_generator", "UnifiedReportGenerator"),
}

__all__ = list(_LAZY_EXPORTS.keys())
__version__ = "1.0.0"


def __getattr__(name: str):
    target = _LAZY_EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    mod_name, attr_name = target
    mod = _import_module(mod_name, package=__name__)
    value = mod if attr_name is None else getattr(mod, attr_name)
    globals()[name] = value
    return value
