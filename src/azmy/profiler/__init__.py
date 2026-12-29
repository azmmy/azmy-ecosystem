"""Lazy public profiler API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "profile": "azmy.backbone_real.profiler.analyzer",
    "compute_quantitative_metrics": "azmy.backbone_real.profiler.metrics",
    "render_md": "azmy.backbone_real.profiler.report",
    "render_json": "azmy.backbone_real.profiler.report",
    "save": "azmy.backbone_real.profiler.report",
    "compare": "azmy.backbone_real.profiler.report",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
