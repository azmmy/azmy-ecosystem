"""Lazy public self_healing API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "HealingDecision": "azmy.backbone_real.self_healing.agent",
    "SelfHealingAgent": "azmy.backbone_real.self_healing.agent",
    "SelfCheckResult": "azmy.backbone_real.self_healing.checker",
    "self_check": "azmy.backbone_real.self_healing.checker",
    "self_log": "azmy.backbone_real.self_healing.logger",
    "SelfRepairResult": "azmy.backbone_real.self_healing.repairer",
    "self_repair": "azmy.backbone_real.self_healing.repairer",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
