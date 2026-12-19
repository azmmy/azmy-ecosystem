#!/usr/bin/env python3
"""Count backbone-agents inventory; emit human + JSON output."""
from __future__ import annotations
import json
import os
import re
import sys
from pathlib import Path

TEST_RE = re.compile(r"^\s*(?:async\s+)?def\s+test_", re.MULTILINE)
COMPILER_DIRS = {"compilers", "framework_adapters"}

def find_backbone() -> Path | None:
    candidates = [
        Path(sys.argv[1]) if len(sys.argv) > 1 else None,
        Path(os.environ["BACKBONE_PATH"]) if os.environ.get("BACKBONE_PATH") else None,
        Path.home() / "systems" / "backbone",
        Path.home() / "backbone-agents",
        Path.cwd().parent / "backbone-agents",
    ]
    for c in candidates:
        if c and c.is_dir():
            return c.resolve()
    return None

def count_translators(root: Path) -> tuple[int, list[str]]:
    stems: set[str] = set()
    for p in root.rglob("*.py"):
        if p.name in {"__init__.py", "base.py"}:
            continue
        if any(part in COMPILER_DIRS for part in p.parts):
            stem = p.stem.lower().replace("_compiler", "")
            stems.add(stem)
    if stems:
        return len(stems), sorted(stems)
    fallback = {p.stem.lower() for p in root.rglob("*.py") if "translator" in p.name.lower()}
    return len(fallback), sorted(fallback)

def main() -> int:
    root = find_backbone()
    report = {
        "found": root is not None,
        "path": str(root) if root else None,
        "files": 0,
        "tests": 0,
        "translators": 0,
        "compiler_modules": [],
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
        report["translators"], report["compiler_modules"] = count_translators(root)

    if not report["found"]:
        print("⚠️  backbone-agents not found (set BACKBONE_PATH); skipping.")
    else:
        print(f"backbone-agents: {report['path']}")
        print(f"  files:        {report['files']}")
        print(f"  tests:        {report['tests']}")
        print(f"  translators:  {report['translators']}")
        print(f"  compilers:    {', '.join(report['compiler_modules'])}")

    out = Path("docs/backbone_stats.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"💾 wrote {out}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
