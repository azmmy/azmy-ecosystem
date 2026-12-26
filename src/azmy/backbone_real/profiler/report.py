"""Profiler — render and save reports."""
from __future__ import annotations
import json
from datetime import datetime
from pathlib import Path
from typing import Any

PROFILES_DIR = Path.home() / ".backbone" / "profiles"


def render_md(data: dict[str, Any]) -> str:
    L = []
    L.append(f"# Profiler — {data.get('project', '?')}")
    L.append("")
    L.append(f"- **Pattern:** {data.get('pattern', '?')}")
    L.append(f"- **Agents:** {data.get('agents_count', 0)}")
    L.append(f"- **Edges:** {data.get('edges_count', 0)}")
    L.append(f"- **Iterations:** {data.get('iterations', 1)}")
    L.append("")
    L.append("## Lint & Analyze")
    L.append("")
    L.append("| Step | Time (ms) | Status |")
    L.append("|---|---|---|")
    lp = data.get("lint_passed")
    lp_str = "pass" if lp else ("fail" if lp is False else "?")
    L.append(f"| lint | {data.get('lint_ms', '?')} | {lp_str} |")
    L.append(f"| analyze | {data.get('analyze_ms', '?')} | "
             f"{data.get('ir_nodes', '?')} nodes, {data.get('ir_edges', '?')} edges |")
    L.append("")
    L.append("## Exports (7 compilers)")
    L.append("")
    L.append("| Compiler | Status | Time (ms) | Files | Size (B) |")
    L.append("|---|---|---|---|---|")
    for name, info in (data.get("exports") or {}).items():
        if not info.get("supported"):
            L.append(f"| {name} | unsupported | - | - | - |")
        elif "error" in info:
            L.append(f"| {name} | error | - | - | - |")
        else:
            L.append(f"| {name} | ok | {info.get('ms', 0)} | "
                     f"{info.get('files', 0)} | {info.get('bytes', 0)} |")
    L.append("")
    return "\n".join(L)


def render_json(data: dict[str, Any]) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)


def save(data: dict[str, Any], out_dir: Path | None = None) -> Path:
    if out_dir is None:
        out_dir = PROFILES_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    path = out_dir / f"{data['project']}-{ts}.json"
    path.write_text(render_json(data), encoding="utf-8")
    return path


def compare(older: dict, newer: dict) -> str:
    L = []
    L.append(f"# Compare: {older.get('project', '?')}")
    L.append("")
    L.append(f"- Older: {older.get('iterations', 1)} iter, pattern={older.get('pattern', '?')}")
    L.append(f"- Newer: {newer.get('iterations', 1)} iter, pattern={newer.get('pattern', '?')}")
    L.append("")
    L.append("| Metric | Older | Newer | Delta |")
    L.append("|---|---|---|---|")
    for key in ("lint_ms", "analyze_ms"):
        o = older.get(key)
        n = newer.get(key)
        if o is not None and n is not None:
            delta = n - o
            L.append(f"| {key} | {o} | {n} | {delta:+.1f} |")
    L.append("")
    L.append("## Exports")
    L.append("")
    L.append("| Compiler | Older ms | Newer ms | Delta |")
    L.append("|---|---|---|---|")
    oe = older.get("exports") or {}
    ne = newer.get("exports") or {}
    for name in sorted(set(oe) | set(ne)):
        o = (oe.get(name) or {}).get("ms")
        n = (ne.get(name) or {}).get("ms")
        if o is not None and n is not None:
            delta = n - o
            L.append(f"| {name} | {o} | {n} | {delta:+.2f} |")
        else:
            L.append(f"| {name} | {o or '-'} | {n or '-'} | - |")
    L.append("")
    return "\n".join(L)
