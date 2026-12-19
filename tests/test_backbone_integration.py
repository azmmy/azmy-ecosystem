"""Smoke tests proving AZMY <-> backbone-agents wiring.

Skips gracefully if backbone-agents is unavailable (e.g., in CI without clone).
Set env BACKBONE_PATH to override the path.
"""
from __future__ import annotations
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]


def _backbone_root() -> Path | None:
    candidates = [
        Path(os.environ["BACKBONE_PATH"]) if os.environ.get("BACKBONE_PATH") else None,
        Path.home() / "backbone-agents",
        REPO.parent / "backbone-agents",
    ]
    for c in candidates:
        if c and c.is_dir():
            return c
    return None


@pytest.fixture(scope="module")
def backbone_root():
    root = _backbone_root()
    if root is None:
        pytest.skip("backbone-agents not available; set BACKBONE_PATH")
    return root


def test_backbone_has_translators(backbone_root: Path):
    assert list(backbone_root.rglob("*translator*.py")), \
        f"no translator modules under {backbone_root}"


def test_backbone_has_tests(backbone_root: Path):
    assert list(backbone_root.rglob("test_*.py")), \
        f"no test files under {backbone_root}"


def test_stats_script_emits_json():
    """The stats script must always emit a valid JSON report."""
    result = subprocess.run(
        [sys.executable, "scripts/backbone_stats.py"],
        cwd=REPO, capture_output=True, text=True, check=True,
    )
    out = REPO / "docs" / "backbone_stats.json"
    assert out.exists(), result.stdout
    data = json.loads(out.read_text(encoding="utf-8"))
    assert set(data) >= {"found", "path", "files", "tests", "translators"}


def test_readme_documents_backbone_mapping():
    readme = (REPO / "README.md").read_text(encoding="utf-8")
    assert "خريطة الربط مع Backbone" in readme
    assert "القيود المعروفة" in readme
