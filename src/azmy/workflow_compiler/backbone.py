"""Lazy workflow compiler APIs delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "SpecificationParser": "azmy.backbone_real.workflow_compiler.specification_parser",
    "WorkflowCompiler": "azmy.backbone_real.workflow_compiler.workflow_compiler",
    "WorkflowIR": "azmy.backbone_real.workflow_compiler.workflow_compiler",
    "WorkflowNode": "azmy.backbone_real.workflow_compiler.workflow_compiler",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
