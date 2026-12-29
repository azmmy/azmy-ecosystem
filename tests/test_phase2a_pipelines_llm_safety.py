"""Tests for Phase 2-a lazy Pipelines, LLM, Safety, and Observability APIs."""

import pytest


def test_pipelines_lazy_exports() -> None:
    import azmy.pipelines as pipelines

    for sym in (
        "BasePipeline",
        "PipelineResult",
        "CoveragePipeline",
        "FormatPipeline",
        "LintPipeline",
        "SecurityPipeline",
        "TestPipeline",
        "TypeCheckPipeline",
    ):
        assert hasattr(pipelines, sym)


def test_llm_lazy_exports() -> None:
    import azmy.llm as llm

    for sym in (
        "LLMAdapter",
        "get_api_key",
        "get_model",
        "get_provider",
        "get_base_url",
        "OfflineProvider",
    ):
        assert hasattr(llm, sym)


def test_safety_lazy_exports() -> None:
    import azmy.safety as safety

    for sym in (
        "check_network_isolation",
        "check_fallback_state",
        "FallbackHandler",
        "Watchdog",
    ):
        assert hasattr(safety, sym)


def test_observability_lazy_exports() -> None:
    import azmy.observability as observability

    for sym in (
        "MetricsCollector",
        "get_metrics_collector",
        "FlowTracer",
        "get_flow_tracer",
        "record_specialist_call",
    ):
        assert hasattr(observability, sym)


def test_unknown_attr_raises() -> None:
    import azmy.llm as llm
    import azmy.observability as observability
    import azmy.pipelines as pipelines
    import azmy.safety as safety

    with pytest.raises(AttributeError):
        _ = pipelines.DoesNotExist
    with pytest.raises(AttributeError):
        _ = llm.DoesNotExist
    with pytest.raises(AttributeError):
        _ = safety.DoesNotExist
    with pytest.raises(AttributeError):
        _ = observability.DoesNotExist
