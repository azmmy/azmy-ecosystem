"""Lazy public performance API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "TTLCache": "azmy.backbone_real.performance.advanced_cache",
    "ObjectPool": "azmy.backbone_real.performance.memory_pool",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
