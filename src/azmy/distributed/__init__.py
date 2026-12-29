"""Lazy public distributed API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "ClusterManager": "azmy.backbone_real.distributed.cluster_manager",
    "NodeInfo": "azmy.backbone_real.distributed.node_registry",
    "NodeRegistry": "azmy.backbone_real.distributed.node_registry",
    "SecureChannel": "azmy.backbone_real.distributed.secure_channel",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
