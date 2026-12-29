"""Lazy public Router and Intent APIs delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "Intent": "azmy.backbone_real.core.router",
    "IntentRouter": "azmy.backbone_real.core.router",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
