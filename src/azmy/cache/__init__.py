"""Lazy public cache API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "LRUCache": "azmy.backbone_real.cache",
    "get_cache": "azmy.backbone_real.cache",
    "compute_hash": "azmy.backbone_real.cache",
    "get_cached": "azmy.backbone_real.cache",
    "set_cached": "azmy.backbone_real.cache",
    "delete_cached": "azmy.backbone_real.cache",
    "clear_cache": "azmy.backbone_real.cache",
    "SemanticCache": "azmy.backbone_real.cache.semantic_cache",
    "get_semantic_cache": "azmy.backbone_real.cache.semantic_cache",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
