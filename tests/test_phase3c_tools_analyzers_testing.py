"""Tests for Phase 3-c lazy agent_tools, analyzers, and testing APIs."""

import pytest


def test_agent_tools_lazy_exports() -> None:
    import azmy.agent_tools as agent_tools

    for sym in (
        "ContractField",
        "AgentContract",
        "SummarizationTool",
        "register_summarization_tool",
        "ToolRegistry",
        "TranslationTool",
        "register_translation_tool",
        "YouTubeTranscriptTool",
        "register_youtube_transcript",
    ):
        assert hasattr(agent_tools, sym)


def test_analyzers_lazy_exports() -> None:
    import azmy.analyzers as analyzers

    for sym in (
        "get_pdf_analyzer",
        "get_image_analyzer",
        "get_complexity_analyzer",
        "get_security_scanner",
        "get_performance_profiler",
        "get_dependency_analyzer",
        "analyze_file",
    ):
        assert hasattr(analyzers, sym)


def test_testing_lazy_exports() -> None:
    import azmy.testing as testing

    for sym in (
        "StressTestConfig",
        "StressTestResult",
        "LoadGenerator",
        "SafeMetrics",
        "SecureMetricsCollector",
        "ReportGenerator",
    ):
        assert hasattr(testing, sym)


def test_unknown_attr_raises() -> None:
    import azmy.agent_tools as agent_tools
    import azmy.analyzers as analyzers
    import azmy.testing as testing

    with pytest.raises(AttributeError):
        _ = agent_tools.DoesNotExist
    with pytest.raises(AttributeError):
        _ = analyzers.DoesNotExist
    with pytest.raises(AttributeError):
        _ = testing.DoesNotExist
