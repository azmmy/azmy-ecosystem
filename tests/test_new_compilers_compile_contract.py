from __future__ import annotations

import ast
from pathlib import Path

import pytest

__import__("pytest").importorskip("azmy.backbone_real.compilers")
from azmy.backbone_real.compilers import REGISTRY


@pytest.mark.parametrize(
    ("compiler_name", "expected_filename"),
    [
        ("dspy", "dspy_program.py"),
        ("haystack", "haystack_pipeline.py"),
        ("semantic_kernel", "semantic_kernel_plugin.py"),
    ],
)
def test_new_compilers_compile_returns_valid_paths(
    tmp_path: Path, compiler_name: str, expected_filename: str
) -> None:
    assert compiler_name in REGISTRY
    compiler = REGISTRY[compiler_name]

    contract = {
        "project_metadata": {
            "name": "chest_xray_analysis",
            "selected_pattern": "pipeline",
            "domain": "medical",
        },
        "pipeline_name": "chest_xray_analysis",
        "agents": [
            {
                "name": "radiologist",
                "description": "Analyzes chest X-ray findings",
                "tools": ["detect_opacity"],
            }
        ],
    }

    out_dir = tmp_path / compiler_name
    generated = compiler.compile(contract, str(out_dir))

    assert isinstance(generated, list)
    assert len(generated) == 1

    artifact_path = Path(generated[0])
    assert artifact_path.name == expected_filename
    assert artifact_path.exists()
    assert artifact_path.is_file()

    source = artifact_path.read_text(encoding="utf-8")
    assert source.strip()
    ast.parse(source)


@pytest.mark.parametrize(
    "compiler_name",
    ["dspy", "haystack", "semantic_kernel"],
)
def test_new_compilers_compile_fallback_without_project_metadata(
    tmp_path: Path, compiler_name: str
) -> None:
    compiler = REGISTRY[compiler_name]
    contract = {"pipeline_name": "fallback_pipe", "agents": []}

    generated = compiler.compile(contract, str(tmp_path / compiler_name))

    assert isinstance(generated, list)
    assert len(generated) == 1
    artifact_path = Path(generated[0])
    assert artifact_path.exists()
    assert artifact_path.read_text(encoding="utf-8").strip()
