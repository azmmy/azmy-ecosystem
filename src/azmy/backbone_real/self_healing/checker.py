"""Self-Check — validate outputs after each operation."""
from __future__ import annotations
import subprocess
try:
    from backbone_agents.paths import get_projects_dir
except ModuleNotFoundError:
    from azmy.backbone_real.paths import get_projects_dir

import ast
import json
import logging
from dataclasses import dataclass, field
from pathlib import Path

from ..pipelines import TestPipeline

logger = logging.getLogger("backbone.self_healing.checker")


@dataclass
class SelfCheckResult:
    """Result of a self-check."""

    passed: bool
    checks: list[dict] = field(default_factory=list)
    failures: list[str] = field(default_factory=list)


def _check_ast(file: Path) -> tuple[bool, str]:
    """Check if a Python file is valid AST and log root cause on failure."""
    try:
        source = file.read_text(encoding="utf-8")
        ast.parse(source)
        return (True, "valid")
    except SyntaxError as e:
        logger.warning("AST syntax error in %s: %s", file, e)
        return (False, f"syntax-error: {e}")
    except (OSError, UnicodeDecodeError) as e:
        logger.exception("Failed reading or decoding Python file %s for AST check", file)
        return (False, f"error: {type(e).__name__}: {e}")


def _check_pytest(project_dir: Path) -> tuple[bool, str]:
    """Run pytest via the isolated TestPipeline (no load on the brain)."""
    report = TestPipeline.run(project_dir=project_dir, timeout=60)

    if report.status == "no-tests-directory":
        return (True, "no-tests")
    if report.status == "no-test-files":
        return (True, "no-test-files")
    if report.error:
        logger.error("TestPipeline reported error for %s: %s", project_dir, report.error)
        return (False, f"error: {report.error}")
    if report.returncode == 0:
        return (True, "passed")
    if report.returncode == 5:
        return (True, "no-tests-collected")
    return (False, f"failed: {report.stdout[-300:]}")


def self_check(project: str, projects_dir: Path | None = None) -> SelfCheckResult:
    """Run self-check on a project after an operation."""
    if projects_dir is None:
        projects_dir = get_projects_dir()
    project_dir = projects_dir / project
    checks = []
    failures = []

    # 1. Contract exists and valid JSON
    contract = project_dir / "contracts.json"
    if not contract.exists():
        failures.append("contract-missing")
        checks.append({"name": "contract-exists", "ok": False})
    else:
        try:
            json.loads(contract.read_text(encoding="utf-8"))
            checks.append({"name": "contract-valid-json", "ok": True})
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
            logger.exception("Contract validation failed for %s (%s)", contract, type(e).__name__)
            failures.append(f"contract-invalid-json: {e}")
            checks.append({"name": "contract-valid-json", "ok": False})

    # 2. Generated files are valid AST
    gen_dir = project_dir / "generated"
    if gen_dir.exists():
        py_files = list(gen_dir.rglob("*.py"))
        if py_files:
            for f in py_files:
                ok, msg = _check_ast(f)
                checks.append({"name": f"ast-{f.name}", "ok": ok, "detail": msg})
                if not ok:
                    failures.append(f"ast-{f.name}: {msg}")
        else:
            checks.append({"name": "generated-files", "ok": False, "detail": "no-python-files"})
            failures.append("no-generated-files")
    else:
        checks.append({"name": "generated-dir", "ok": True, "detail": "not-present (no export yet)"})

    # 3. Pytest (if tests exist)
    ok, msg = _check_pytest(project_dir)
    checks.append({"name": "pytest", "ok": ok, "detail": msg})
    if not ok:
        failures.append(f"pytest: {msg}")

    passed = len(failures) == 0
    return SelfCheckResult(passed=passed, checks=checks, failures=failures)
