"""Lazy public web_ui namespace delegating to backbone_real."""

from importlib import import_module
from typing import Any


def __getattr__(name: str) -> Any:
    mod = import_module("azmy.backbone_real.web_ui")
    if hasattr(mod, name):
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
