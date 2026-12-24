#!/usr/bin/env python3
"""Report line-level BLE001, S110, S112, RUF012, and F401 findings for stash files."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGET_CODES = {"BLE001", "S110", "S112", "RUF012", "F401"}


def _stash_files(stash_ref: str) -> list[str]:
    proc = subprocess.run(
        ["git", "stash", "show", "--name-only", stash_ref],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=True,
    )
    return [line.strip() for line in proc.stdout.splitlines() if line.strip().endswith(".py")]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stash", default="stash@{0}", help="Git stash reference")
    args = parser.parse_args()

    files = _stash_files(args.stash)
    total = 0
    for rel in files:
        if not (ROOT / rel).exists():
            continue
        proc = subprocess.run(
            ["ruff", "check", rel, "--output-format", "json"],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
        if not proc.stdout.strip():
            continue
        rows = [
            r for r in json.loads(proc.stdout) if r.get("code") in TARGET_CODES
        ]
        if not rows:
            continue
        print(f"=== {rel} ({len(rows)}) ===")
        for r in rows:
            loc = r.get("location", {})
            line = loc.get("row", "?")
            col = loc.get("column", "?")
            print(f"  L{line}:{col} [{r.get('code')}] {r.get('message')}")
            total += 1
    print(f"Total deferred findings: {total}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
