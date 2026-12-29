"""Lazy public gpu API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "TuningRecommendation": "azmy.backbone_real.gpu.auto_tuner",
    "JITAutoTuner": "azmy.backbone_real.gpu.auto_tuner",
    "CUDACodeGenerator": "azmy.backbone_real.gpu.codegen",
    "ComputeNode": "azmy.backbone_real.gpu.compute_ir",
    "ComputeEdge": "azmy.backbone_real.gpu.compute_ir",
    "ComputeGraph": "azmy.backbone_real.gpu.compute_ir",
    "MatMulOp": "azmy.backbone_real.gpu.ops",
    "ConvOp": "azmy.backbone_real.gpu.ops",
    "ElementWiseOp": "azmy.backbone_real.gpu.ops",
    "SASSInstruction": "azmy.backbone_real.gpu.sass_inspector",
    "SASSInspector": "azmy.backbone_real.gpu.sass_inspector",
    "StallReport": "azmy.backbone_real.gpu.stall_analyzer",
    "AdvancedStallAnalyzer": "azmy.backbone_real.gpu.stall_analyzer",
    "TensorType": "azmy.backbone_real.gpu.types",
    "ScalarType": "azmy.backbone_real.gpu.types",
    "MemoryType": "azmy.backbone_real.gpu.types",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
