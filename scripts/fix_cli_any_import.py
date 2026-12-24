#!/usr/bin/env python3
"""Ensure Any is imported in src/azmy/cli.py after ruff autofixes."""

from __future__ import annotations

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLI_PATH = ROOT / "src/azmy/cli.py"


def main() -> int:
    text = CLI_PATH.read_text(encoding="utf-8")
    tree = ast.parse(text, filename=str(CLI_PATH))

    has_any = any(
        isinstance(node, ast.ImportFrom)
        and node.module == "typing"
        and any(alias.name == "Any" for alias in node.names)
        for node in ast.walk(tree)
    )
    if has_any:
        print("src/azmy/cli.py: Any already imported")
        return 0

    lines = text.splitlines(keepends=True)
    insert_at = 0
    for idx, line in enumerate(lines):
        if line.startswith(("from __future__ import", "import ", "from ")):
            insert_at = idx + 1
        elif insert_at > 0 and line.strip() == "":
            break

    lines.insert(insert_at, "from typing import Any\n")
    updated = "".join(lines)
    ast.parse(updated, filename=str(CLI_PATH))
    CLI_PATH.write_text(updated, encoding="utf-8")
    print("src/azmy/cli.py: added from typing import Any")
    return 0


if __name__ == "__main__":
    sys.exit(main())
