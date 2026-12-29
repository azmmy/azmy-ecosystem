"""Lazy public reasoning API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "ThoughtStep": "azmy.backbone_real.reasoning.chain_of_thought",
    "ChainOfThought": "azmy.backbone_real.reasoning.chain_of_thought",
    "ChainOfThoughtEngine": "azmy.backbone_real.reasoning.chain_of_thought",
    "ThoughtNode": "azmy.backbone_real.reasoning.tree_of_thought",
    "TreeOfThought": "azmy.backbone_real.reasoning.tree_of_thought",
    "TreeOfThoughtEngine": "azmy.backbone_real.reasoning.tree_of_thought",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
