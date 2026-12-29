"""Lazy public observability API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "MetricsCollector": "azmy.backbone_real.observability.metrics",
    "get_metrics_collector": "azmy.backbone_real.observability.metrics",
    "FlowTracer": "azmy.backbone_real.observability.tracing",
    "get_flow_tracer": "azmy.backbone_real.observability.tracing",
    "record_specialist_call": "azmy.backbone_real.observability.instrumentation",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
