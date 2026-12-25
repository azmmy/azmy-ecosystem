"""Tests for live capability detection + LocalBackboneBridge."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from azmy.bridge.backbone_adapter import LocalBackboneBridge, load_backbone_bridge
from azmy.bridge.capabilities import detect_capabilities


def _make_fake(tmp_path: Path) -> Path:
    (tmp_path / "compilers").mkdir()
    (tmp_path / "compilers" / "langgraph.py").write_text("x")
    (tmp_path / "compilers" / "crewai.py").write_text("x")
    (tmp_path / "compilers" / "__init__.py").write_text("x")
    (tmp_path / "compilers" / "base.py").write_text("x")
    (tmp_path / "compilers" / "test_generator.py").write_text("x")
    (tmp_path / "framework_adapters").mkdir()
    (tmp_path / "framework_adapters" / "langchain_compiler.py").write_text("x")
    (tmp_path / "framework_adapters" / "__init__.py").write_text("x")
    sp = tmp_path / "agents" / "specialists"
    sp.mkdir(parents=True)
    (sp / "vision.py").write_text("x")
    (sp / "code.py").write_text("x")
    (tmp_path / "kernels").mkdir()
    (tmp_path / "kernels" / "arabic_kernel.py").write_text("x")
    (tmp_path / "multi_agent").mkdir()
    return tmp_path


def test_detect_with_env(tmp_path: Path, monkeypatch) -> None:
    root = _make_fake(tmp_path)
    monkeypatch.setenv("BACKBONE_PATH", str(root))
    caps = detect_capabilities()
    assert caps.found is True and caps.source == "env"
    assert set(caps.compilers) == {"langgraph", "crewai"}
    assert caps.framework_adapters == ["langchain_compiler"]
    assert caps.specialists == ["code", "vision"]
    assert caps.kernels == ["arabic"]
    assert caps.modules["multi_agent"] is True
    assert caps.modules["negotiation"] is False


def test_detect_missing(monkeypatch) -> None:
    monkeypatch.delenv("BACKBONE_PATH", raising=False)
    monkeypatch.setattr(importlib.util, "find_spec", lambda name: None)
    caps = detect_capabilities()
    assert caps.found is False and caps.source == "none" and caps.root is None


def test_local_bridge_status_available(tmp_path: Path, monkeypatch) -> None:
    root = _make_fake(tmp_path)
    monkeypatch.setenv("BACKBONE_PATH", str(root))
    st = LocalBackboneBridge().status()
    assert st.available is True and st.mode == "backbone_local"


def test_local_bridge_capabilities_action(tmp_path: Path, monkeypatch) -> None:
    root = _make_fake(tmp_path)
    monkeypatch.setenv("BACKBONE_PATH", str(root))
    res = LocalBackboneBridge().run_contract({"id": "c1", "action": "capabilities"})
    assert res["ok"] is True and res["capabilities"]["found"] is True


def test_local_bridge_unsupported_action(tmp_path: Path, monkeypatch) -> None:
    root = _make_fake(tmp_path)
    monkeypatch.setenv("BACKBONE_PATH", str(root))
    res = LocalBackboneBridge().run_contract({"id": "c1", "action": "launch_rocket"})
    assert res["ok"] is False and "unsupported action" in res["error"]


def test_loader_prefers_local(tmp_path: Path, monkeypatch) -> None:
    root = _make_fake(tmp_path)
    monkeypatch.setenv("BACKBONE_PATH", str(root))
    assert isinstance(load_backbone_bridge(), LocalBackboneBridge)


@pytest.mark.integration
def test_real_backbone_capabilities() -> None:
    caps = detect_capabilities()
    if not caps.found:
        pytest.skip("backbone source not available")
    assert len(caps.compilers) >= 10
    assert len(caps.framework_adapters) >= 2
    assert len(caps.specialists) >= 20
    assert len(caps.kernels) == 5
    assert caps.modules["multi_agent"] is True


def test_capabilities_detects_workflow_engine():
    """unit — workflow_engine موجود في _MODULE_KEYS ويُكتشف."""
    from azmy.bridge.capabilities import detect_capabilities

    c = detect_capabilities()
    if not c.found:
        pytest.skip("backbone not present")
    assert "workflow_engine" in c.modules
    assert c.modules["workflow_engine"] is True
    assert "learning" in c.modules
    assert len(c.modules) == 13  # كان 12، +learning


def test_capabilities_module_keys_are_all_present_on_disk():
    """integration — كل مفتاح في modules يشير إلى مجلد موجود."""
    from azmy.bridge.capabilities import detect_capabilities

    c = detect_capabilities()
    if not c.found:
        pytest.skip("backbone not present")
    assert all(
        c.modules.values()
    ), f"مفاتيح فاشلة: {[k for k, v in c.modules.items() if not v]}"


def test_wrapped_backbone_modules_is_field():
    """Unit: wrapped_backbone_modules is a real field, not a property alias."""
    from azmy.bridge.capabilities import Capabilities

    caps = Capabilities(found=False, root=None, source="test")
    assert caps.wrapped_backbone_modules == []
    assert "wrapped_backbone_modules" in caps.to_dict()


def test_wrapped_backbone_modules_maps_from_wrappers():
    """Integration: mapping from azmy wrappers to backbone module names."""
    from azmy.bridge.capabilities import detect_capabilities

    c = detect_capabilities()
    if not c.found:
        pytest.skip("backbone not present")
    mapping = {
        "delegation": "orchestration",
        "swarms": "negotiation",
        "messaging": "distributed",
        "workflow": "workflow_engine",
        "llm_integration": "llm_integration",
    }
    for azmy_name, backbone_name in mapping.items():
        if azmy_name in c.wrapped_modules:
            assert (
                backbone_name in c.wrapped_backbone_modules
            ), f"{azmy_name} wrapped but {backbone_name} not in wrapped_backbone_modules"
    assert len(c.wrapped_backbone_modules) == len(set(c.wrapped_backbone_modules))
