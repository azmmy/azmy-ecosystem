#!/usr/bin/env python3
"""Repeatable verification suite for azmy swarm CLI, tests, and formatting."""

from __future__ import annotations

import base64
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _run(
    cmd: list[str],
    *,
    env: dict[str, str] | None = None,
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    print(f"+ {' '.join(cmd)}")
    proc = subprocess.run(
        cmd,
        cwd=ROOT,
        env=env,
        text=True,
        capture_output=True,
    )
    if proc.stdout:
        print(proc.stdout.rstrip())
    if proc.stderr:
        print(proc.stderr.rstrip(), file=sys.stderr)
    if check and proc.returncode != 0:
        raise subprocess.CalledProcessError(proc.returncode, cmd)
    return proc


def main() -> int:
    backbone_src = Path.home() / "systems/backbone/src"
    pythonpath_parts = [str(ROOT / "src")]
    if backbone_src.is_dir():
        pythonpath_parts.append(str(backbone_src))

    env = os.environ.copy()
    existing_pp = env.get("PYTHONPATH", "")
    if existing_pp:
        pythonpath_parts.append(existing_pp)
    env["PYTHONPATH"] = ":".join(pythonpath_parts)

    secret_b64 = base64.b64encode(os.urandom(32)).decode("ascii")
    env["AZMY_SWARM_BUS_SECRET"] = secret_b64

    # 1. Formatting check
    _run(
        [
            "black",
            "--check",
            "src/azmy/cli.py",
            "tests/test_cli.py",
            "tests/test_swarms.py",
            "scripts/apply_swarm_cli_fix.py",
            "scripts/verify_swarm.py",
        ]
    )

    # 2. Swarm unit & integration tests
    _run(
        [
            "pytest",
            "tests/test_cli.py",
            "tests/test_swarms.py",
            "-k",
            "swarm",
            "-q",
            "-W",
            "ignore::DeprecationWarning",
        ],
        env=env,
    )

    # 3. CLI smoke: status (expected rc=0)
    status_proc = _run(["azmy", "swarm", "status", "--json"], env=env)
    if '"ok": true' not in status_proc.stdout.lower():
        print("Error: unexpected swarm status output.", file=sys.stderr)
        return 1

    # 4. CLI smoke: dispatch against unregistered target (expected rc=1 + clear stderr)
    dispatch_proc = _run(
        ["azmy", "swarm", "dispatch", "--goal", "audit release artifacts", "--json"],
        env=env,
        check=False,
    )
    if dispatch_proc.returncode != 1:
        print(
            f"Error: expected dispatch rc=1 for unknown target, got {dispatch_proc.returncode}.",
            file=sys.stderr,
        )
        return 1
    if "unknown swarm target" not in dispatch_proc.stderr:
        print(
            "Error: expected 'unknown swarm target' message on stderr.",
            file=sys.stderr,
        )
        return 1

    print("verify_swarm: ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
