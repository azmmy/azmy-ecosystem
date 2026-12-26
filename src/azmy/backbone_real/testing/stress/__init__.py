"""وحدة اختبار الإجهاد الآمن (Stress Testing Module)"""
from __future__ import annotations

from importlib import import_module as _import_module

_LAZY_EXPORTS: dict[str, tuple[str, str | None]] = {
    "LoadGenerator": (".load_generator", "LoadGenerator"),
    "StressTestConfig": (".load_generator", "StressTestConfig"),
    "StressTestResult": (".load_generator", "StressTestResult"),
    "SecureMetricsCollector": (".metrics_collector", "SecureMetricsCollector"),
    "SafeMetrics": (".metrics_collector", "SafeMetrics"),
    "ReportGenerator": (".report_generator", "ReportGenerator"),
}

__all__ = list(_LAZY_EXPORTS.keys())


def __getattr__(name: str):
    target = _LAZY_EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    mod_name, attr_name = target
    mod = _import_module(mod_name, package=__name__)
    value = mod if attr_name is None else getattr(mod, attr_name)
    globals()[name] = value
    return value
