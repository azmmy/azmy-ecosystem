from __future__ import annotations

import importlib
import importlib.util
from pathlib import Path

import pytest


def test_src_azmy_compilers_adapter_package_structure() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    compilers_dir = repo_root / "src" / "azmy" / "compilers"

    assert compilers_dir.is_dir()
    entries = sorted(p.name for p in compilers_dir.iterdir() if p.name != "__pycache__")
    expected = ["__init__.py", "adapter.py", "contracts.py"]
    assert entries == expected, f"unexpected entries: {entries}"
    assert (compilers_dir / "__init__.py").stat().st_size > 0


def test_backbone_real_compilers_is_actual_reference() -> None:
    try:
        spec = importlib.util.find_spec("azmy.backbone_real.compilers")
    except ModuleNotFoundError as exc:
        pytest.skip(f"optional reference package absent: {exc}")

    if spec is None:
        pytest.skip("optional reference package absent: azmy.backbone_real.compilers")

    module = importlib.import_module("azmy.backbone_real.compilers")
    assert module is not None
