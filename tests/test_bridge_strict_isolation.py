import pytest

from azmy.bridge import backbone_adapter
from azmy.bridge.backbone_adapter import (
    BridgeUnavailableError,
    FallbackBridge,
    load_backbone_bridge,
)


def test_load_backbone_bridge_strict_raises_when_unavailable(monkeypatch):
    monkeypatch.setattr(
        backbone_adapter,
        "detect_capabilities",
        lambda: type("Caps", (), {"found": False})(),
    )

    def _raise_import(_name):
        raise ImportError("missing")

    monkeypatch.setattr(backbone_adapter.importlib, "import_module", _raise_import)
    monkeypatch.setattr(backbone_adapter.shutil, "which", lambda _cmd: None)

    assert isinstance(load_backbone_bridge(allow_fallback=True), FallbackBridge)
    with pytest.raises(BridgeUnavailableError):
        load_backbone_bridge(allow_fallback=False)
