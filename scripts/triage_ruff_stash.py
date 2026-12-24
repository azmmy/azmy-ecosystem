#!/usr/bin/env python3
"""Classify stash (or working tree) Python files into safe vs BLE001/RUF012 groups."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RISKY_RULES = {"BLE001", "RUF012", "S110", "S112"}


def _git_output(args: list[str]) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=True,
    )
    return proc.stdout


def _stash_files(stash_ref: str) -> list[str]:
    out = _git_output(["stash", "show", "--name-only", stash_ref])
    return [line.strip() for line in out.splitlines() if line.strip().endswith(".py")]


def _ruff_codes_for_file(rel_path: str) -> set[str]:
    target = ROOT / rel_path
    if not target.exists():
        return set()
    proc = subprocess.run(
        ["ruff", "check", rel_path, "--output-format", "json"],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    raw = proc.stdout.strip()
    if not raw:
        return set()
    try:
        items = json.loads(raw)
    except json.JSONDecodeError:
        return set(re.findall(r"\b(?:BLE001|RUF012|S110|S112|F401|F821|F811|I001)\b", raw))
    codes: set[str] = set()
    for item in items:
        code = item.get("code")
        if isinstance(code, str):
            codes.add(code)
    return codes


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stash", default="stash@{0}", help="Git stash reference")
    parser.add_argument(
        "--checkout-safe",
        action="store_true",
        help="Checkout safe files from stash into working tree (non-destructive to stash)",
    )
    parser.add_argument(
        "--write-manifest",
        default="output/ruff_stash_triage.json",
        help="Path to write JSON triage report",
    )
    args = parser.parse_args()

    files = _stash_files(args.stash)
    safe: list[str] = []
    init_reexports: list[str] = []
    deferred: dict[str, list[str]] = {}

    for rel in files:
        codes = _ruff_codes_for_file(rel)
        risky = sorted(codes & RISKY_RULES)
        if risky:
            deferred[rel] = risky
        elif rel.endswith("__init__.py") and "F401" in codes:
            init_reexports.append(rel)
        else:
            safe.append(rel)

    report = {
        "stash_ref": args.stash,
        "total_py_files": len(files),
        "safe_for_3_16_11": sorted(safe),
        "init_reexports_review": sorted(init_reexports),
        "deferred_ble001_ruf012": deferred,
    }

    manifest_path = ROOT / args.write_manifest
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"Stash: {args.stash} | Total .py: {len(files)}")
    print(f"Safe ({len(safe)}): {', '.join(report['safe_for_3_16_11']) or 'none'}")
    print(
        f"__init__ F401 ({len(init_reexports)}): "
        f"{', '.join(report['init_reexports_review']) or 'none'}"
    )
    print(f"Deferred BLE001/RUF012 ({len(deferred)}):")
    for path, codes in sorted(deferred.items()):
        print(f"  - {path}: {', '.join(codes)}")
    print(f"Manifest written -> {manifest_path}")

    if args.checkout_safe and safe:
        cmd = ["git", "checkout", args.stash, "--", *safe]
        print(f"+ {' '.join(cmd)}")
        subprocess.run(cmd, cwd=ROOT, check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
