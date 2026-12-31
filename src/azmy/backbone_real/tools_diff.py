"""backbone diff — compare two text files (generated code, contracts)."""
from __future__ import annotations
import difflib
from pathlib import Path


def diff(file1: str, file2: str, context: int = 3) -> dict:
    """Compare two text files. Returns dict with diff lines and stats."""
    p1, p2 = Path(file1), Path(file2)
    if not p1.exists():
        return {"error": f"file not found: {file1}"}
    if not p2.exists():
        return {"error": f"file not found: {file2}"}
    try:
        text1 = p1.read_text(encoding="utf-8", errors="ignore").splitlines(keepends=False)
        text2 = p2.read_text(encoding="utf-8", errors="ignore").splitlines(keepends=False)
    except Exception as e:
        return {"error": f"cannot read: {e}"}

    diff_lines = list(difflib.unified_diff(
        text1, text2,
        fromfile=str(p1), tofile=str(p2),
        lineterm="", n=context,
    ))

    added = sum(1 for line in diff_lines if line.startswith("+") and not line.startswith("+++"))
    removed = sum(1 for line in diff_lines if line.startswith("-") and not line.startswith("---"))

    return {
        "file1": str(p1),
        "file2": str(p2),
        "diff": diff_lines,
        "added": added,
        "removed": removed,
        "identical": len(diff_lines) == 0,
    }
