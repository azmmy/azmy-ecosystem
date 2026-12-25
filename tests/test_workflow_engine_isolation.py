import sys

import pytest

from azmy.workflow_engine import (
    WorkflowEngineUnavailableError,
    load_workflow_engine_adapter,
)


def test_workflow_engine_import_does_not_load_backbone_real(monkeypatch):
    monkeypatch.delitem(sys.modules, "azmy.backbone_real", raising=False)
    monkeypatch.setitem(sys.modules, "azmy.backbone_real.workflow_engine", None)
    import azmy.workflow_engine as wf_pkg

    assert wf_pkg is not None
    assert "azmy.backbone_real" not in sys.modules


def test_workflow_engine_fallback_and_strict_when_module_absent(monkeypatch):
    monkeypatch.setitem(sys.modules, "azmy.backbone_real.workflow_engine", None)
    adapter = load_workflow_engine_adapter(allow_fallback=True)
    assert adapter.available is False
    assert adapter.run("demo", {"step": 1})["ok"] is False
    with pytest.raises(WorkflowEngineUnavailableError):
        load_workflow_engine_adapter(allow_fallback=False)


def test_workflow_engine_missing_symbol_respects_fallback_and_strict(monkeypatch):
    empty_mod = type("EmptyWorkflowMod", (), {})()
    monkeypatch.setitem(sys.modules, "azmy.backbone_real.workflow_engine", empty_mod)
    adapter = load_workflow_engine_adapter(allow_fallback=True)
    assert adapter.available is False
    with pytest.raises(WorkflowEngineUnavailableError, match="WorkflowEngine missing"):
        load_workflow_engine_adapter(allow_fallback=False)


def test_workflow_engine_delegates_to_injected_backbone_module(monkeypatch):
    class FakeWorkflowEngine:
        def run(self, workflow_name: str, payload: dict):
            return {"ok": True, "workflow": workflow_name, "payload": payload}

    fake_mod = type("FakeWorkflowMod", (), {"WorkflowEngine": FakeWorkflowEngine})()
    monkeypatch.setitem(sys.modules, "azmy.backbone_real.workflow_engine", fake_mod)
    adapter = load_workflow_engine_adapter(allow_fallback=False)
    assert adapter.available is True
    assert adapter.run("pipeline", {"x": 2}) == {
        "ok": True,
        "workflow": "pipeline",
        "payload": {"x": 2},
    }


def test_load_backbone_symbol_handles_import_error_gracefully(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify that ImportError during module load is captured and re-raised with context."""

    def mock_import_module(name: str):
        raise ImportError(f"No module named '{name}'")

    monkeypatch.setattr("importlib.import_module", mock_import_module)

    import pytest

    from azmy.workflow.engine_adapter import _load_backbone_symbol

    with pytest.raises(
        ImportError, match="Unable to load TestAttr from backbone workflow_engine"
    ):
        _load_backbone_symbol(("fake.module1", "fake.module2"), "TestAttr")
