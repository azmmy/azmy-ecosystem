"""Lazy public sync API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "sync_git": "azmy.backbone_real.sync.git_sync",
    "sync_local": "azmy.backbone_real.sync.local_sync",
    "sync_projects": "azmy.backbone_real.sync.local_sync",
    "Manifest": "azmy.backbone_real.sync.manifest",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
