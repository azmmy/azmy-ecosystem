"""Lazy public compiler API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "HIPCodeGenerator": "azmy.backbone_real.compiler.backends.amd_hip",
    "ComputeNode": "azmy.backbone_real.compiler.distributed_pipeline",
    "DistributedShard": "azmy.backbone_real.compiler.distributed_pipeline",
    "DistributedPipelineOrchestrator": "azmy.backbone_real.compiler.distributed_pipeline",
    "JITExecutionRuntime": "azmy.backbone_real.compiler.jit_runtime",
    "MLIROperation": "azmy.backbone_real.compiler.mlir_bridge",
    "BackboneMLIRModule": "azmy.backbone_real.compiler.mlir_bridge",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
