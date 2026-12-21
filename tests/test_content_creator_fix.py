from __future__ import annotations

import dataclasses
import importlib.util
import warnings
from typing import Any

import pytest

from azmy.adapters.content_creator import ScriptResult, VideoScriptStudioAgent

REQUIRED_METADATA_KEYS = ("topic", "provider")


def _assert_script_result_contract(
    result: Any,
    *,
    expected_topic: str,
    expected_duration: str,
    expected_tone: str | None = None,
) -> None:
    assert isinstance(result, ScriptResult)
    assert dataclasses.is_dataclass(result)
    for attr in ("success", "content", "metadata"):
        assert hasattr(result, attr)
    assert isinstance(result.success, bool) and result.success is True
    assert isinstance(result.content, str) and result.content.strip()
    assert expected_topic in result.content
    assert expected_duration in result.content
    if expected_tone is not None:
        assert expected_tone in result.content

    assert isinstance(result.metadata, dict)
    for key in REQUIRED_METADATA_KEYS:
        assert key in result.metadata
    assert result.metadata["topic"] == expected_topic
    assert (
        isinstance(result.metadata["provider"], str)
        and result.metadata["provider"].strip()
    )


def test_process_method_exists() -> None:
    agent = VideoScriptStudioAgent()
    assert callable(getattr(agent, "process", None))


def test_process_execution_and_script_result_contract() -> None:
    agent = VideoScriptStudioAgent()
    result = agent.process(
        topic="مستقبل الذكاء الاصطناعي", tone="حماسي", duration="60s"
    )
    _assert_script_result_contract(
        result,
        expected_topic="مستقبل الذكاء الاصطناعي",
        expected_duration="60s",
        expected_tone="حماسي",
    )


def test_backward_compatibility_run_warning_and_contract() -> None:
    agent = VideoScriptStudioAgent()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        result = agent.run(topic="اختبار التوافق", duration="30s")
    dep = [w for w in caught if issubclass(w.category, DeprecationWarning)]
    assert len(dep) == 1
    _assert_script_result_contract(
        result,
        expected_topic="اختبار التوافق",
        expected_duration="30s",
        expected_tone="مهني",
    )


def test_script_result_metadata_is_isolated_per_call() -> None:
    agent = VideoScriptStudioAgent()
    first = agent.process(topic="الموضوع الأول", tone="هادئ", duration="15s")
    second = agent.process(topic="الموضوع الثاني", tone="سريع", duration="45s")
    assert first.metadata is not second.metadata
    assert first.metadata["topic"] != second.metadata["topic"]


def test_adapter_remains_independent_of_missing_optional_packages() -> None:
    for pkg in ("azmy.learning", "azmy.runtime", "semantic_kernel"):
        try:
            present = importlib.util.find_spec(pkg) is not None
        except ModuleNotFoundError:
            present = False
        if not present:
            pytest.skip(f"optional package absent as expected: {pkg}")
