"""Lazy public ir API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "analyze": "azmy.backbone_real.ir.analyze",
    "dce": "azmy.backbone_real.ir.passes",
    "constant_folding": "azmy.backbone_real.ir.passes",
    "sequential_fusion": "azmy.backbone_real.ir.passes",
    "optimize": "azmy.backbone_real.ir.passes",
    "IRNode": "azmy.backbone_real.ir.schema",
    "IREdge": "azmy.backbone_real.ir.schema",
    "ExecutionMode": "azmy.backbone_real.ir.schema",
    "IRGraph": "azmy.backbone_real.ir.schema",
    "SemanticASTAnalyzer": "azmy.backbone_real.ir.semantic_analyzer",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
