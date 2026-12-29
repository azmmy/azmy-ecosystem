"""Lazy public testing API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "StressTestConfig": "azmy.backbone_real.testing.stress.load_generator",
    "StressTestResult": "azmy.backbone_real.testing.stress.load_generator",
    "LoadGenerator": "azmy.backbone_real.testing.stress.load_generator",
    "SafeMetrics": "azmy.backbone_real.testing.stress.metrics_collector",
    "SecureMetricsCollector": "azmy.backbone_real.testing.stress.metrics_collector",
    "ReportGenerator": "azmy.backbone_real.testing.stress.report_generator",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
