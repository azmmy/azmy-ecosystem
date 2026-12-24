import sys
import pytest

from azmy.security import SecurityUnavailableError, load_security_adapter


def test_security_import_does_not_load_backbone_real(monkeypatch):
    monkeypatch.delitem(sys.modules, "azmy.backbone_real", raising=False)
    monkeypatch.delitem(sys.modules, "azmy.backbone_real.security", raising=False)

    import azmy.security as sec_pkg

    assert sec_pkg is not None
    assert "azmy.backbone_real" not in sys.modules


def test_security_fallback_when_backbone_real_absent(monkeypatch):
    monkeypatch.delitem(sys.modules, "azmy.backbone_real.security", raising=False)

    adapter = load_security_adapter(allow_fallback=True)
    assert adapter.available is False

    with pytest.raises(SecurityUnavailableError):
        load_security_adapter(allow_fallback=False)


def test_security_delegates_to_injected_backbone_module(monkeypatch):
    class FakeSecurityService:
        def verify_token(self, token: str) -> bool:
            return token == "ok"

    fake_mod = type("FakeSecurityMod", (), {"SecurityService": FakeSecurityService})()
    monkeypatch.setitem(sys.modules, "azmy.backbone_real.security", fake_mod)

    adapter = load_security_adapter(allow_fallback=False)
    assert adapter.available is True
    assert adapter.verify_token("ok") is True
