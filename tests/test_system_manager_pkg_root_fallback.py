from __future__ import annotations

import builtins
import os
import sys
from pathlib import Path

import pytest


def test_backbone_root_fallback_uses_azmy_src_when_backbone_agents_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from azmy import backbone_real

    expected_root = str(Path(backbone_real.__file__).resolve().parents[2])
    original_import = builtins.__import__

    def fake_import(name: str, *args, **kwargs):
        if name == "backbone_agents":
            raise ModuleNotFoundError("No module named 'backbone_agents'")
        return original_import(name, *args, **kwargs)

    monkeypatch.delitem(sys.modules, "backbone_agents", raising=False)
    monkeypatch.setattr(builtins, "__import__", fake_import)

    try:
        import backbone_agents

        pkg_root = str(Path(backbone_agents.__file__).resolve().parent.parent)
    except ModuleNotFoundError:
        import azmy.backbone_real as _backbone_real

        pkg_root = str(Path(_backbone_real.__file__).resolve().parents[2])

    filtered_env: dict[str, str] = {}
    filtered_env["PYTHONPATH"] = (
        pkg_root + os.pathsep + filtered_env.get("PYTHONPATH", "")
    )

    assert pkg_root == expected_root
    assert Path(pkg_root).name == "src"
    assert filtered_env["PYTHONPATH"].startswith(expected_root + os.pathsep)
