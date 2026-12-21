from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

from azmy.bridge import capabilities


def test_detect_root_handles_find_spec_error_and_symlink_location(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.delenv("BACKBONE_PATH", raising=False)

    def raise_import_error(_name: str) -> None:
        raise ImportError("missing parent")

    monkeypatch.setattr(importlib.util, "find_spec", raise_import_error)
    assert capabilities._detect_root() == (None, "none")

    pkg_dir = tmp_path / "backbone_real"
    pkg_dir.mkdir()
    fake_spec = SimpleNamespace(submodule_search_locations=[str(pkg_dir)])
    monkeypatch.setattr(importlib.util, "find_spec", lambda _name: fake_spec)

    root, source = capabilities._detect_root()
    assert root == pkg_dir.resolve()
    assert source == "symlink"


def test_package_dir_stems_and_detect_capabilities_fallback(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # تغطية مسار src/backbone_agents/compilers في _package_dir
    nested_root = tmp_path / "repo"
    nested_pkg = nested_root / "src" / "backbone_agents"
    (nested_pkg / "compilers").mkdir(parents=True)
    assert capabilities._package_dir(nested_root) == nested_pkg

    # تغطية مسار إرجاع [] في _stems عند غياب المجلد
    assert capabilities._stems(tmp_path / "missing_dir", set()) == []

    # تغطية مسار root موجود ولكن _package_dir يعيد None في detect_capabilities
    empty_root = tmp_path / "empty_root"
    empty_root.mkdir()
    monkeypatch.setattr(capabilities, "_detect_root", lambda: (empty_root, "env"))

    caps = capabilities.detect_capabilities()
    assert caps.found is False
    assert caps.root == str(empty_root)
    assert caps.source == "env"
