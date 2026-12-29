"""Lazy public tui API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "render_events": "azmy.backbone_real.tui.dashboard",
    "render_dashboard": "azmy.backbone_real.tui.dashboard",
    "watch": "azmy.backbone_real.tui.dashboard",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
