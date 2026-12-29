"""Lazy public cluster API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "ClusterOrchestrator": "azmy.backbone_real.cluster.orchestrator",
    "TaskMessage": "azmy.backbone_real.cluster.protocol",
    "ResultMessage": "azmy.backbone_real.cluster.protocol",
    "HeartbeatMessage": "azmy.backbone_real.cluster.protocol",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
