#!/usr/bin/env python3
"""Idempotently bump project version in pyproject.toml."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PYPROJECT = ROOT / "pyproject.toml"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", help="Target semantic version, e.g. 3.16.11")
    args = parser.parse_args()

    target = args.version.strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+(?:[a-zA-Z0-9._-]*)?", target):
        print(f"Invalid version string: {target}", file=sys.stderr)
        return 2

    raw = PYPROJECT.read_text(encoding="utf-8")
    pattern = re.compile(r'^(version\s*=\s*")([^"]+)(")', re.MULTILINE)
    match = pattern.search(raw)
    if not match:
        print("Could not find version entry in pyproject.toml", file=sys.stderr)
        return 1

    current = match.group(2)
    if current == target:
        print(f"pyproject.toml already at {target}")
        return 0

    updated = pattern.sub(rf"\g<1>{target}\g<3>", raw, count=1)
    PYPROJECT.write_text(updated, encoding="utf-8")
    print(f"pyproject.toml -> {target} (was {current})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
