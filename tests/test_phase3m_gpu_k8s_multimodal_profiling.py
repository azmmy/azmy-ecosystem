"""Tests for Phase 3-m lazy gpu, k8s, multimodal, and performance_profiling APIs."""

import sys
import pytest


def test_lazy_imports_do_not_eagerly_load_backbone_submodules() -> None:
    for mod in (
        "azmy.gpu",
        "azmy.k8s",
        "azmy.multimodal",
        "azmy.performance_profiling",
        "azmy.backbone_real.gpu.auto_tuner",
        "azmy.backbone_real.k8s.operator",
        "azmy.backbone_real.multimodal.ingestion_gateway",
        "azmy.backbone_real.performance_profiling.function_profiler",
    ):
        sys.modules.pop(mod, None)

    import azmy.gpu  # noqa: F401
    import azmy.k8s  # noqa: F401
    import azmy.multimodal  # noqa: F401
    import azmy.performance_profiling  # noqa: F401

    assert "azmy.backbone_real.gpu.auto_tuner" not in sys.modules
    assert "azmy.backbone_real.k8s.operator" not in sys.modules
    assert "azmy.backbone_real.multimodal.ingestion_gateway" not in sys.modules
    assert (
        "azmy.backbone_real.performance_profiling.function_profiler" not in sys.modules
    )


def test_gpu_lazy_exports() -> None:
    import azmy.gpu as gpu_pkg

    for sym in (
        "TuningRecommendation",
        "JITAutoTuner",
        "CUDACodeGenerator",
        "ComputeNode",
        "ComputeEdge",
        "ComputeGraph",
        "MatMulOp",
        "ConvOp",
        "ElementWiseOp",
        "SASSInstruction",
        "SASSInspector",
        "StallReport",
        "AdvancedStallAnalyzer",
        "TensorType",
        "ScalarType",
        "MemoryType",
    ):
        assert hasattr(gpu_pkg, sym)


def test_k8s_lazy_exports() -> None:
    import azmy.k8s as k8s_pkg

    for sym in ("AgentDeploymentSpec", "KubernetesAgentOperator"):
        assert hasattr(k8s_pkg, sym)


def test_multimodal_lazy_exports() -> None:
    import azmy.multimodal as mm_pkg

    for sym in (
        "analyze_office_safely",
        "analyze_pdf_safely",
        "MediaType",
        "MediaAnalysis",
        "IngestionGateway",
        "LazyMediaLoader",
        "SandboxResult",
        "SandboxRunner",
    ):
        assert hasattr(mm_pkg, sym)


def test_performance_profiling_lazy_exports() -> None:
    import azmy.performance_profiling as prof_pkg

    for sym in ("FunctionProfiler", "MemoryProfiler", "PerformanceReport"):
        assert hasattr(prof_pkg, sym)


def test_unknown_attr_raises() -> None:
    import azmy.gpu as gpu_pkg
    import azmy.k8s as k8s_pkg
    import azmy.multimodal as mm_pkg
    import azmy.performance_profiling as prof_pkg

    with pytest.raises(AttributeError):
        _ = gpu_pkg.DoesNotExist
    with pytest.raises(AttributeError):
        _ = k8s_pkg.DoesNotExist
    with pytest.raises(AttributeError):
        _ = mm_pkg.DoesNotExist
    with pytest.raises(AttributeError):
        _ = prof_pkg.DoesNotExist
