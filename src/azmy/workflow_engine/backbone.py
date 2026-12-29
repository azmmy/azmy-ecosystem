"""Lazy workflow engine APIs delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "WorkflowEngine": "azmy.backbone_real.workflow_engine",
    "WorkflowParser": "azmy.backbone_real.workflow_engine.parser",
    "WorkflowAgentGenerator": "azmy.backbone_real.workflow_engine.agent_generator",
    "CodeTranspiler": "azmy.backbone_real.workflow_engine.transpiler",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
