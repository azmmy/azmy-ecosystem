"""Lazy public templates API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "get_template": "azmy.backbone_real.templates",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
