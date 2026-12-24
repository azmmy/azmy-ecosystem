import json
import sys
import pytest

from azmy.cli import main


def _run_cli(monkeypatch, argv):
    monkeypatch.setattr(sys, "argv", ["azmy", *argv])
    try:
        rc = main()
    except SystemExit as exc:
        rc = 0 if exc.code is None else int(exc.code)
    return 0 if rc is None else rc


def test_cli_security_status_fallback_json(monkeypatch, capsys):
    monkeypatch.delitem(sys.modules, "azmy.backbone_real.security", raising=False)
    rc = _run_cli(monkeypatch, ["security", "status", "--json"])
    assert rc == 0
    data = json.loads(capsys.readouterr().out)
    assert data["available"] is False
    assert data["mode"] == "fallback"


def test_cli_security_status_strict_returns_2(monkeypatch, capsys):
    monkeypatch.delitem(sys.modules, "azmy.backbone_real.security", raising=False)
    rc = _run_cli(monkeypatch, ["security", "status", "--strict", "--json"])
    assert rc == 2
    data = json.loads(capsys.readouterr().out)
    assert data["available"] is False
    assert data["strict"] is True


def test_cli_security_status_available_with_injected_module(monkeypatch, capsys):
    class FakeSecurityService:
        def verify_token(self, token: str) -> bool:
            return token == "ok"

    fake_mod = type("FakeSecurityMod", (), {"SecurityService": FakeSecurityService})()
    monkeypatch.setitem(sys.modules, "azmy.backbone_real.security", fake_mod)

    rc = _run_cli(monkeypatch, ["security", "status", "--strict", "--json"])
    assert rc == 0
    data = json.loads(capsys.readouterr().out)
    assert data["available"] is True
    assert data["mode"] == "backbone_real"
