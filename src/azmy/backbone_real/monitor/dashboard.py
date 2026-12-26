"""Monitor dashboard — ASCII and JSON renderers."""
from __future__ import annotations
import json
from typing import Any


def render_text(data: dict[str, Any]) -> str:
    L: list[str] = []
    L.append("=" * 60)
    L.append(f"  Backbone Monitor — v{data.get('version', '?')}")
    L.append("=" * 60)
    L.append(f"  Python:   {data.get('python', '?')}")
    L.append(f"  API Key:  {'OK' if data.get('api_key_present') else 'MISSING'}")
    L.append(f"  Model:    {data.get('model', '?')}")
    g = data.get("git") or {}
    if g:
        L.append(f"  Git:      {g.get('branch', '?')}@{g.get('commit', '?')}")
    L.append("")
    L.append("  --- Metrics ---")
    m = data.get("metrics") or {}
    if "error" in m:
        L.append(f"  Error: {m['error']}")
    else:
        L.append(f"  Calls:    {m.get('count', 0)}")
        L.append(f"  Cost:     ${m.get('total_cost_usd', 0):.6f}")
        L.append(f"  Tokens:   {m.get('total_tokens_in', 0)} in / {m.get('total_tokens_out', 0)} out")
        L.append(f"  Duration: {m.get('total_duration_ms', 0):.1f} ms")
        by_op = m.get("by_operation") or {}
        if by_op:
            L.append("  By operation:")
            for op, d in by_op.items():
                L.append(f"    {op}: {d['count']} calls, {d['duration_ms']:.0f}ms")
        recent = m.get("recent") or []
        if recent:
            L.append("  Recent:")
            for r in recent:
                L.append(f"    {r['operation']}: {r['duration_ms']}ms")
    L.append("")
    L.append("  --- Cache ---")
    c = data.get("cache") or {}
    if c:
        L.append(f"  Size: {c.get('size', 0)}/{c.get('max_size', '?')}")
        L.append(f"  TTL:  {c.get('ttl_seconds', 0)}s")
    else:
        L.append("  (no data)")
    L.append("=" * 60)
    return "\n".join(L)


def render_json(data: dict[str, Any]) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)
