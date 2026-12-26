"""Self-Repair — attempt to fix issues found by self-check.

If repair fails, generates a 'search request' for external help.
Works offline-first: never blocks on network.
"""
from __future__ import annotations

import ast
import logging
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

logger = logging.getLogger("backbone.self_healing.repairer")


@dataclass
class SelfRepairResult:
    """Result of a self-repair."""

    repaired: bool
    actions: list[str] = field(default_factory=list)
    failed: list[str] = field(default_factory=list)
    search_request: str = ""
    attempts: int = 1
    max_retries: int = 2
    quarantined: bool = False


def _run(cmd: list[str], cwd: Path, timeout: int = 60) -> tuple[bool, str]:
    """Run a command. Returns (success, message) and logs root cause on error."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        if r.returncode != 0:
            logger.warning("Command %s failed with exit code %s", cmd, r.returncode)
        return (r.returncode == 0, (r.stdout + r.stderr)[-300:])
    except (subprocess.TimeoutExpired, OSError) as e:
        logger.exception("Command %s failed with %s", cmd, type(e).__name__)
        return (False, f"{type(e).__name__}: {e}")


def _build_search_request(error: str, attempted: list[str]) -> str:
    """Build a search request for external help."""
    return (
        f"🔍 SELF-HEALING REQUIRES EXTERNAL SEARCH\n"
        f"   Error: {error[:200]}\n"
        f"   Attempted: {', '.join(attempted)}\n"
        f"   Please search online for: {error[:100]}\n"
        f"   Logged to V4_JOURNAL.md"
    )


def self_repair(project: str, projects_dir: Path | None = None, max_retries: int = 2) -> SelfRepairResult:
    """Attempt to repair issues found by self-check."""
    if projects_dir is None:
        from ..paths import get_projects_dir
        projects_dir = get_projects_dir()
    project_dir = projects_dir / project
    repo_root = Path.cwd()
    actions = []
    failed = []

    # Action 1: Reinstall editable (fix broken link)
    ok, msg = _run([sys.executable, "-m", "pip", "install", "-e", ".", "--no-deps"], repo_root)
    actions.append(f"pip-install-editable: {'ok' if ok else 'fail'}")
    if not ok:
        failed.append(f"pip-install: {msg}")

    # Action 2: Ensure uuid_utils==0.10.0
    ok, msg = _run([sys.executable, "-m", "pip", "install", "--no-deps", "uuid_utils==0.10.0"], repo_root)
    actions.append(f"uuid_utils-0.10.0: {'ok' if ok else 'fail'}")
    if not ok:
        failed.append(f"uuid_utils: {msg}")

    # Action 3: Re-export with --force (if generated files are broken)
    gen_dir = project_dir / "generated"
    if gen_dir.exists():
        py_files = list(gen_dir.rglob("*.py"))
        broken = False
        for f in py_files:
            try:
                ast.parse(f.read_text(encoding="utf-8"))
            except (SyntaxError, OSError, UnicodeDecodeError) as e:
                logger.warning("Broken generated file %s (%s): %s", f, type(e).__name__, e)
                broken = True
                break
        if broken:
            ok, msg = _run(
                ["backbone", "export", project, "--target", "langgraph", "--force"],
                repo_root,
            )
            actions.append(f"re-export-force: {'ok' if ok else 'fail'}")
            if not ok:
                failed.append(f"re-export: {msg}")

    repaired = len(failed) == 0
    search_request = ""
    quarantined = False
    if not repaired:
        search_request = _build_search_request(
            error="; ".join(failed),
            attempted=actions,
        )
        if max_retries <= 1:
            quarantined = True  # no more retries allowed
    return SelfRepairResult(
        repaired=repaired,
        actions=actions,
        failed=failed,
        search_request=search_request,
        attempts=1,
        max_retries=max_retries,
        quarantined=quarantined,
    )
