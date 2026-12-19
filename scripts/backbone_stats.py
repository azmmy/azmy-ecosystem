#!/usr/bin/env python3
"""Count backbone-agents inventory; emit human + JSON output.

Usage:
    python3 scripts/backbone_stats.py [path-to-backbone-agents]

Resolution order:
    1. CLI arg
    2. env BACKBONE_PATH
    3. ~/backbone-agents
    4. ../backbone-agents
"""
from __future__ import annotations
import json
import os
import re
import sys
from pathlib import Path

TEST_RE = re.compile(r"^\s*def\s+test_", re.MULTILINE)


def find_backbone() -> Path | None:
    candidates = [
        Path(sys.argv[1]) if len(sys.argv) > 1 else None,
        Path(os.environ["BACKBONE_PATH"]) if os.environ.get("BACKBONE_PATH") else None,
        Path.home() / "backbone-agents",
        Path.cwd().parent / "backbone-agents",
    ]
    for c in candidates:
        if c and c.is_dir():
            return c.resolve()
    return None


def main() -> int:
    root = find_backbone()
    report = {
        "found": root is not None,
        "path": str(root) if root else None,
        "files": 0,
        "tests": 0,
        "translators": 0,
    }
    if root is not None:
        py_files = list(root.rglob("*.py"))
        report["files"] = len(py_files)
        for p in py_files:
            try:
                src = p.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            report["tests"] += len(TEST_RE.findall(src))
        report["translators"] = sum(
            1 for p in py_files if "translator" in p.name.lower()
        )

    # human output
    if not report["found"]:
        print("⚠️  backbone-agents not found (set BACKBONE_PATH); skipping.")
    else:
        print(f"backbone-agents: {report['path']}")
        print(f"  files:        {report['files']}")
        print(f"  tests:        {report['tests']}")
        print(f"  translators:  {report['translators']}")

    # machine output for PWA / CI
    out = Path("docs/backbone_stats.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"💾 wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
