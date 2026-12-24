from __future__ import annotations

import importlib

import pytest

from azmy.adapters.content_creator import (
    NormalizedScriptContract,
    ScriptResult,
    VideoScriptStudioAgent,
    normalize_script_result_for_delegation,
)


def test_normalize_script_result_from_agent_process() -> None:
    script = VideoScriptStudioAgent().process(
        topic="الذكاء الاصطناعي المحلي", tone="واضح", duration="45s"
    )
    normalized = normalize_script_result_for_delegation(script)
    payload = normalized.to_dict()
    assert isinstance(normalized, NormalizedScriptContract)
    assert normalized.status == "completed"
    assert payload["metadata"]["agent_id"] == "video_script_studio"


def test_normalize_isolates_metadata_mutation() -> None:
    script = ScriptResult(success=True, content="نص", metadata={"topic": "عزل"})
    normalized = normalize_script_result_for_delegation(script)
    normalized.metadata["topic"] = "معدّل"
    assert script.metadata["topic"] == "عزل"


def test_normalize_failed_result_marks_status_failed() -> None:
    script = ScriptResult(success=False, content="", metadata={"topic": "فشل"})
    assert normalize_script_result_for_delegation(script).status == "failed"


def test_normalize_rejects_none() -> None:
    with pytest.raises(ValueError):
        normalize_script_result_for_delegation(None)


def test_normalize_survives_missing_bridge_contracts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        importlib,
        "import_module",
        lambda name: (_ for _ in ()).throw(ModuleNotFoundError(name)),
    )
    script = ScriptResult(success=True, content="محتوى", metadata={"topic": "عزل"})
    normalized = normalize_script_result_for_delegation(script)
    assert normalized.bridge_status_name is None
    assert normalized.status == "completed"
