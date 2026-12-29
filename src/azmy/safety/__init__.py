"""Lazy public safety API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "check_network_isolation": "azmy.backbone_real.safety",
    "check_fallback_state": "azmy.backbone_real.safety",
    "FallbackHandler": "azmy.backbone_real.safety.fallback_actions",
    "Watchdog": "azmy.backbone_real.safety.watchdog",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
