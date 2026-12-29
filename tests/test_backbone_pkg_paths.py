from __future__ import annotations

import importlib
import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

from azmy.backbone_real import _pkg_paths


def test_import_backbone_module_falls_back_when_backbone_agents_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    suffix = "llm.constants"
    expected_name = f"azmy.backbone_real.{suffix}"
    expected_mod = importlib.import_module(expected_name)

    def fake_find_spec(name: str, package: str | None = None):
        if name == "backbone_agents" or name.startswith("backbone_agents."):
            return None
        return importlib.util.find_spec(name, package)

    real_import_module = importlib.import_module

    def fake_import_module(name: str, package: str | None = None) -> ModuleType:
        if name == "backbone_agents" or name.startswith("backbone_agents."):
            raise ModuleNotFoundError(f"No module named '{name}'")
        return real_import_module(name, package)

    monkeypatch.setattr(_pkg_paths.importlib.util, "find_spec", fake_find_spec)
    monkeypatch.setattr(_pkg_paths.importlib, "import_module", fake_import_module)

    assert _pkg_paths.resolve_backbone_prefix() == "azmy.backbone_real"
    loaded = _pkg_paths.import_backbone_module(suffix)
    assert loaded is expected_mod
    assert loaded.__name__ == expected_name


def test_resolve_specialists_dir_respects_active_prefix(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    (tmp_path / "src" / "azmy" / "backbone_real" / "agents").mkdir(parents=True)
    (tmp_path / "src" / "backbone_agents" / "agents").mkdir(parents=True)

    monkeypatch.setattr(
        _pkg_paths, "resolve_backbone_prefix", lambda: "azmy.backbone_real"
    )
    assert _pkg_paths.resolve_specialists_dir(tmp_path) == (
        tmp_path / "src" / "azmy" / "backbone_real" / "agents" / "specialists"
    )

    monkeypatch.setattr(
        _pkg_paths, "resolve_backbone_prefix", lambda: "backbone_agents"
    )
    assert _pkg_paths.resolve_specialists_dir(tmp_path) == (
        tmp_path / "src" / "backbone_agents" / "agents" / "specialists"
    )
