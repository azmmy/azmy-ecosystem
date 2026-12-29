"""Lazy public pattern recognizer API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "Pattern": "azmy.backbone_real.learning.pattern_recognizer",
    "PatternRecognizer": "azmy.backbone_real.learning.pattern_recognizer",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
