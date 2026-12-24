import importlib.util
import sys
from types import ModuleType, SimpleNamespace

from azmy.bridge.backbone_adapter import load_backbone_bridge
from azmy.bridge.backbone_adapter import FallbackBridge, load_backbone_bridge
from azmy.bridge.capabilities import _detect_root, detect_capabilities


def test_adapter_skips_non_callable_factory(monkeypatch):
    mod = ModuleType("backbone_agents.bridge")
    mod.create_bridge = "not-callable"
    monkeypatch.setitem(sys.modules, "backbone_agents.bridge", mod)
    monkeypatch.delenv("BACKBONE_PATH", raising=False)
    monkeypatch.setattr(
        "azmy.bridge.backbone_adapter.detect_capabilities",
        lambda: SimpleNamespace(found=False),
    )
    monkeypatch.setattr("azmy.bridge.backbone_adapter.shutil.which", lambda _bin: None)

    bridge = load_backbone_bridge()
    assert isinstance(bridge, FallbackBridge)


def test_detect_root_ignores_non_directory_backbone_path(monkeypatch, tmp_path):
    not_a_dir = tmp_path / "backbone.txt"
    not_a_dir.write_text("stub", encoding="utf-8")
    monkeypatch.setenv("BACKBONE_PATH", str(not_a_dir))
    monkeypatch.setattr(importlib.util, "find_spec", lambda _name: None)

    root, source = _detect_root()
    assert root is None
    assert source == "none"


def test_detect_root_ignores_non_directory_submodule_location(monkeypatch, tmp_path):
    missing_loc = tmp_path / "missing_backbone_real"
    spec = SimpleNamespace(submodule_search_locations=[str(missing_loc)])
    monkeypatch.delenv("BACKBONE_PATH", raising=False)
    monkeypatch.setattr(importlib.util, "find_spec", lambda _name: spec)

    root, source = _detect_root()
    assert root is None
    assert source == "none"
    assert detect_capabilities().found is False
