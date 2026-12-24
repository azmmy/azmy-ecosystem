import sys
import pytest

from azmy.sandbox import SandboxUnavailableError, load_sandbox_adapter


def test_sandbox_import_does_not_load_backbone_real(monkeypatch):
    monkeypatch.delitem(sys.modules, "azmy.backbone_real", raising=False)
    monkeypatch.delitem(sys.modules, "azmy.backbone_real.sandbox", raising=False)
    import azmy.sandbox as sb_pkg

    assert sb_pkg is not None
    assert "azmy.backbone_real" not in sys.modules


def test_sandbox_fallback_when_backbone_real_absent(monkeypatch):
    monkeypatch.delitem(sys.modules, "azmy.backbone_real.sandbox", raising=False)
    adapter = load_sandbox_adapter(allow_fallback=True)
    assert adapter.available is False
    assert adapter.run("echo hi")["ok"] is False
    with pytest.raises(SandboxUnavailableError):
        load_sandbox_adapter(allow_fallback=False)


def test_sandbox_delegates_to_injected_backbone_module(monkeypatch):
    class FakeSandboxRunner:
        def run(self, command: str):
            return {"ok": True, "cmd": command}

    fake_mod = type("FakeSandboxMod", (), {"SandboxRunner": FakeSandboxRunner})()
    monkeypatch.setitem(sys.modules, "azmy.backbone_real.sandbox", fake_mod)
    adapter = load_sandbox_adapter(allow_fallback=False)
    assert adapter.available is True
    assert adapter.run("echo hi") == {"ok": True, "cmd": "echo hi"}
