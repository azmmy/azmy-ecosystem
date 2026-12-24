#!/usr/bin/env python3
"""Apply safe, scoped ruff fixes and verify tests without touching unrelated areas."""

from __future__ import annotations

import ast
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGETS = ["src/azmy", "tests", "scripts"]


def _run(cmd: list[str], *, env: dict[str, str] | None = None) -> None:
    print(f"+ {' '.join(cmd)}")
    subprocess.run(cmd, cwd=ROOT, env=env, check=True)


def _verify_python_syntax() -> None:
    for base in TARGETS:
        base_path = ROOT / base
        if not base_path.exists():
            continue
        for py_file in sorted(base_path.rglob("*.py")):
            ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))


def main() -> int:
    backbone_src = Path.home() / "systems/backbone/src"
    env = os.environ.copy()
    pp = [str(ROOT / "src")]
    if backbone_src.is_dir():
        pp.append(str(backbone_src))
    if env.get("PYTHONPATH"):
        pp.append(env["PYTHONPATH"])
    env["PYTHONPATH"] = ":".join(pp)

    # 1. Safe autofixes on scoped Python trees
    _run(["ruff", "check", "--fix", *TARGETS])

    # 2. Syntax check across all patched Python files
    _verify_python_syntax()

    # 3. Re-check black on swarm & scripts (keeps existing repo style baseline intact)
    if (ROOT / "scripts/verify_swarm.py").exists():
        _run([sys.executable, "scripts/verify_swarm.py"], env=env)

    # 4. Full test suite guard
    _run(["pytest", "-q", "-W", "ignore::DeprecationWarning"], env=env)

    # 5. Summary of remaining ruff findings (non-blocking report)
    proc = subprocess.run(
        ["ruff", "check", *TARGETS, "--statistics"],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    if proc.stdout.strip():
        print("=== Remaining ruff statistics ===")
        print(proc.stdout.strip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
