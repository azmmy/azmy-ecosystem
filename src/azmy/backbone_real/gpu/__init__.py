"""GPU package — Compute IR, ops, codegen, PTX, stalls, SASS."""
from __future__ import annotations

# Compute IR
from .compute_ir import ComputeGraph, ComputeNode, ComputeEdge
from .types import TensorType, ScalarType, MemoryType
from .ops import MatMulOp, ConvOp, ElementWiseOp

# Codegen
from .codegen import CUDACodeGenerator
from .auto_tuner import JITAutoTuner

# Analysis
from .stall_analyzer import analyze_stalls, AdvancedStallAnalyzer
from .sass_inspector import SASSInspector

__all__ = [
    "ComputeGraph", "ComputeNode", "ComputeEdge",
    "TensorType", "ScalarType", "MemoryType",
    "MatMulOp", "ConvOp", "ElementWiseOp",
    "CUDACodeGenerator", "JITAutoTuner",
    "analyze_stalls", "AdvancedStallAnalyzer",
    "SASSInspector",
]
