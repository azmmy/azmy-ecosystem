"""Lazy public classifier API delegating to backbone_real."""

from importlib import import_module
from typing import Any


def __getattr__(name: str) -> Any:
    if name == "InputClassifier":
        mod = import_module("azmy.backbone_real.agents.classifier")
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
