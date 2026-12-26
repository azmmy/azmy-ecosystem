"""Profiler — deep performance analysis for a project."""
from __future__ import annotations
import json
try:
    from backbone_agents.paths import get_projects_dir
except ModuleNotFoundError:
    from azmy.backbone_real.paths import get_projects_dir
import tempfile
import time
from pathlib import Path
from typing import Any


def _supports(compiler, pattern: str) -> bool:
    """Check if compiler supports pattern (method API OR non-empty attribute)."""
    meth = getattr(compiler, "supports_pattern", None)
    if callable(meth):
        try:
            res = meth(pattern)
            if res is not None:
                return bool(res)
        except Exception:
            return False
    sp = getattr(compiler, "supported_patterns", None)
    if sp:
        return pattern in sp
    return False


def _load_contract(project_dir: Path) -> dict:
    path = project_dir / "contracts.json"
    if not path.is_file():
        raise FileNotFoundError(f"contracts.json not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def profile(project: str, projects_dir: Path | None = None,
            iterations: int = 1) -> dict[str, Any]:
    """Profile a project end-to-end (lint, analyze, export x 7)."""
    from ..linter import lint_all
    from ..ir.analyze import analyze
    from ..compilers import REGISTRY

    if projects_dir is None:
        projects_dir = get_projects_dir()
    project_dir = Path(projects_dir) / project
    if not project_dir.is_dir():
        raise FileNotFoundError(f"project not found: {project_dir}")

    contract = _load_contract(project_dir)
    meta = contract.get("project_metadata", {})

    result: dict[str, Any] = {
        "project": project,
        "iterations": iterations,
        "pattern": meta.get("selected_pattern", "?"),
        "agents_count": len(contract.get("agents", [])),
        "edges_count": len(contract.get("edges", [])),
        "exports": {},
    }

    # Lint
    try:
        t0 = time.perf_counter()
        lint_result: dict = {}
        for _ in range(iterations):
            lint_result = lint_all(str(project_dir))
        result["lint_ms"] = round((time.perf_counter() - t0) * 1000 / iterations, 2)
        result["lint_passed"] = bool(lint_result.get("passed"))
    except Exception as e:
        result["lint_error"] = str(e)[:200]

    # Analyze
    try:
        t0 = time.perf_counter()
        ir = None
        for _ in range(iterations):
            ir = analyze(contract)
        result["analyze_ms"] = round((time.perf_counter() - t0) * 1000 / iterations, 2)
        if ir is not None:
            result["ir_nodes"] = len(ir.nodes)
            result["ir_edges"] = len(ir.edges)
    except Exception as e:
        result["analyze_error"] = str(e)[:200]

    # Exports
    for name, compiler in REGISTRY.items():
        if not _supports(compiler, result["pattern"]):
            result["exports"][name] = {"supported": False}
            continue
        try:
            t0 = time.perf_counter()
            with tempfile.TemporaryDirectory() as tmp:
                paths = compiler.compile(contract, Path(tmp))
                total_bytes = sum(
                    Path(p).stat().st_size for p in paths if Path(p).exists()
                )
            ms = (time.perf_counter() - t0) * 1000
            result["exports"][name] = {
                "supported": True,
                "ms": round(ms, 2),
                "files": len(paths),
                "bytes": total_bytes,
            }
        except Exception as e:
            result["exports"][name] = {
                "supported": True,
                "error": str(e)[:120],
            }

    from .metrics import compute_quantitative_metrics
    result["quantitative_metrics"] = compute_quantitative_metrics(result)
    return result
