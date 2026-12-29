"""Lazy public analyzers API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "get_pdf_analyzer": "azmy.backbone_real.analyzers",
    "get_image_analyzer": "azmy.backbone_real.analyzers",
    "get_complexity_analyzer": "azmy.backbone_real.analyzers",
    "get_security_scanner": "azmy.backbone_real.analyzers",
    "get_performance_profiler": "azmy.backbone_real.analyzers",
    "get_dependency_analyzer": "azmy.backbone_real.analyzers",
    "analyze_file": "azmy.backbone_real.analyzers",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
