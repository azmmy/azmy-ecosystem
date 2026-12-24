import json
import sys

from azmy.cli import main


def _run_cli(monkeypatch, argv):
    monkeypatch.setattr(sys, "argv", ["azmy", *argv])
    try:
        rc = main()
    except SystemExit as exc:
        rc = 0 if exc.code is None else int(exc.code)
    return 0 if rc is None else rc


def test_cli_workflow_status_fallback_json(monkeypatch, capsys):
    monkeypatch.delitem(
        sys.modules, "azmy.backbone_real.workflow_engine", raising=False
    )
    rc = _run_cli(monkeypatch, ["workflow", "status", "--json"])
    assert rc == 0
    data = json.loads(capsys.readouterr().out)
    assert data["available"] is False
    assert data["mode"] == "fallback"


def test_cli_workflow_status_strict_returns_2(monkeypatch, capsys):
    monkeypatch.delitem(
        sys.modules, "azmy.backbone_real.workflow_engine", raising=False
    )
    rc = _run_cli(monkeypatch, ["workflow", "status", "--strict", "--json"])
    assert rc == 2
    data = json.loads(capsys.readouterr().out)
    assert data["available"] is False
    assert data["strict"] is True


def test_cli_workflow_status_missing_symbol_strict_returns_2(monkeypatch, capsys):
    empty_mod = type("EmptyWorkflowMod", (), {})()
    monkeypatch.setitem(sys.modules, "azmy.backbone_real.workflow_engine", empty_mod)
    rc = _run_cli(monkeypatch, ["workflow", "status", "--strict", "--json"])
    assert rc == 2
    data = json.loads(capsys.readouterr().out)
    assert data["available"] is False
    assert "WorkflowEngine missing" in data["error"]


def test_cli_workflow_status_available_with_injected_module(monkeypatch, capsys):
    class FakeWorkflowEngine:
        def run(self, workflow_name: str, payload: dict):
            return {"ok": True, "workflow": workflow_name, "payload": payload}

    fake_mod = type("FakeWorkflowMod", (), {"WorkflowEngine": FakeWorkflowEngine})()
    monkeypatch.setitem(sys.modules, "azmy.backbone_real.workflow_engine", fake_mod)
    rc = _run_cli(monkeypatch, ["workflow", "status", "--strict", "--json"])
    assert rc == 0
    data = json.loads(capsys.readouterr().out)
    assert data["available"] is True
    assert data["mode"] == "backbone_real"
