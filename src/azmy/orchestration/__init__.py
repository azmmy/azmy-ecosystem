"""Lazy public orchestration API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "AgentProfile": "azmy.backbone_real.orchestration.agent_registry",
    "AgentRegistry": "azmy.backbone_real.orchestration.agent_registry",
    "Task": "azmy.backbone_real.orchestration.task_delegator",
    "TaskDelegator": "azmy.backbone_real.orchestration.task_delegator",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
