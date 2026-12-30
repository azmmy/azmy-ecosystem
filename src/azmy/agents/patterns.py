"""Lazy public pattern detection and registry APIs.

Delegates to backbone_real.
"""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "PatternSpec": "azmy.backbone_real.agents.patterns.pattern_registry",
    "PatternRegistry": "azmy.backbone_real.agents.patterns.pattern_registry",
    "PatternSelector": "azmy.backbone_real.agents.patterns.pattern_selector",
    "bootstrap_default_patterns": "azmy.backbone_real.agents.patterns",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
