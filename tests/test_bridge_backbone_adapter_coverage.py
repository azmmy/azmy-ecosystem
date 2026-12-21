from __future__ import annotations

import importlib
import shutil
from types import SimpleNamespace

import pytest

from azmy.bridge import backbone_adapter


def test_load_backbone_bridge_falls_back_to_cli_bridge(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("BACKBONE_PROJECTS_DIR", "/tmp/projects")
    monkeypatch.setenv("BACKBONE_VAULT_DIR", "/tmp/vault")

    monkeypatch.setattr(
        backbone_adapter,
        "detect_capabilities",
        lambda: SimpleNamespace(found=False),
    )

    def _missing_module(_name: str):
        raise ModuleNotFoundError("backbone_agents.bridge absent")

    monkeypatch.setattr(importlib, "import_module", _missing_module)
    monkeypatch.setattr(shutil, "which", lambda _cmd: "/usr/local/bin/backbone")

    captured: dict[str, object] = {}

    class FakeCliBridge:
        def __init__(
            self,
            *,
            binary: str,
            projects_dir: str | None,
            vault_dir: str | None,
        ) -> None:
            captured["binary"] = binary
            captured["projects_dir"] = projects_dir
            captured["vault_dir"] = vault_dir

    monkeypatch.setattr(backbone_adapter, "CliBackboneBridge", FakeCliBridge)

    bridge = backbone_adapter.load_backbone_bridge()
    assert isinstance(bridge, FakeCliBridge)
    assert captured == {
        "binary": "/usr/local/bin/backbone",
        "projects_dir": "/tmp/projects",
        "vault_dir": "/tmp/vault",
    }


def test_load_backbone_bridge_falls_back_to_fallback_bridge(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        backbone_adapter,
        "detect_capabilities",
        lambda: SimpleNamespace(found=False),
    )

    def _missing_module(_name: str):
        raise ModuleNotFoundError("backbone_agents.bridge absent")

    monkeypatch.setattr(importlib, "import_module", _missing_module)
    monkeypatch.setattr(shutil, "which", lambda _cmd: None)

    captured: dict[str, object] = {}

    class FakeFallbackBridge:
        def __init__(self, *, reason: str) -> None:
            captured["reason"] = reason

    monkeypatch.setattr(backbone_adapter, "FallbackBridge", FakeFallbackBridge)

    bridge = backbone_adapter.load_backbone_bridge()
    assert isinstance(bridge, FakeFallbackBridge)
    assert captured["reason"] == "neither backbone package nor CLI available"
