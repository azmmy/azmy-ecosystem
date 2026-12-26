"""Monitor data collector — gathers live system state."""
from __future__ import annotations
import os
import subprocess
import sys
from pathlib import Path
from typing import Any


def _git_info(repo: Path | None = None) -> dict[str, str]:
    if repo is None:
        repo = Path(__file__).resolve().parent.parent.parent.parent
    info: dict[str, str] = {}
    try:
        r = subprocess.run(
            ["git", "-C", str(repo), "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True, timeout=2,
        )
        if r.returncode == 0:
            info["commit"] = r.stdout.strip()
        r = subprocess.run(
            ["git", "-C", str(repo), "branch", "--show-current"],
            capture_output=True, text=True, timeout=2,
        )
        if r.returncode == 0 and r.stdout.strip():
            info["branch"] = r.stdout.strip()
    except Exception:
        pass
    return info


def _cache_info() -> dict[str, Any]:
    try:
        from ..cache import get_cache
        c = get_cache()
        return {
            "size": len(c._cache) if hasattr(c, "_cache") else 0,
            "max_size": getattr(c, "max_size", 0),
            "ttl_seconds": getattr(c, "ttl", 0),
        }
    except Exception:
        return {}


def _metrics_info() -> dict[str, Any]:
    try:
        from .. import metrics
        agg = metrics.aggregate()
        records = metrics._load_records()
        recent = records[-5:] if records else []
        return {
            "count": agg["count"],
            "total_duration_ms": round(agg["total_duration_ms"], 1),
            "total_tokens_in": agg["total_tokens_in"],
            "total_tokens_out": agg["total_tokens_out"],
            "total_cost_usd": round(agg["total_cost_usd"], 6),
            "by_operation": agg["by_operation"],
            "recent": recent,
        }
    except Exception as e:
        return {"error": str(e)}


def collect() -> dict[str, Any]:
    from .. import __version__
    return {
        "version": __version__,
        "python": sys.version.split()[0],
        "api_key_present": bool(os.getenv("GOOGLE_API_KEY")),
        "model": os.getenv("BACKBONE_LLM_MODEL", "gemini-3.5-flash-lite"),
        "git": _git_info(),
        "cache": _cache_info(),
        "metrics": _metrics_info(),
    }
