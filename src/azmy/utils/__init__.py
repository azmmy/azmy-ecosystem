"""Lazy public utils API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "is_arabic_shaper_ready": "azmy.backbone_real.utils.arabic_display",
    "shape_for_display": "azmy.backbone_real.utils.arabic_display",
    "term_print": "azmy.backbone_real.utils.arabic_display",
    "render_outputs_summary": "azmy.backbone_real.utils.arabic_display",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
