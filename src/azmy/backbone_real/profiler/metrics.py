"""Quantitative performance metrics helpers for profiler and monitor."""
from __future__ import annotations

from typing import Any


def compute_quantitative_metrics(profile_result: dict[str, Any]) -> dict[str, Any]:
    """Compute unified quantitative latency and throughput metrics from a profile run."""
    iterations = max(1, int(profile_result.get("iterations") or 1))
    lint_ms = float(profile_result.get("lint_ms") or 0.0)
    analyze_ms = float(profile_result.get("analyze_ms") or 0.0)

    exports = profile_result.get("exports") or {}
    supported_exports = [
        info for info in exports.values()
        if isinstance(info, dict) and info.get("supported") and "ms" in info
    ]
    export_ms_sum = sum(float(info.get("ms") or 0.0) for info in supported_exports)
    export_avg_ms = round(export_ms_sum / len(supported_exports), 2) if supported_exports else 0.0

    stage_ms_total = round(lint_ms + analyze_ms + export_ms_sum, 2)
    effective_ms = stage_ms_total if stage_ms_total > 0.0 else 0.001
    throughput_ops_per_sec = round((iterations * 1000.0) / effective_ms, 2)

    return {
        "iterations": iterations,
        "lint_ms": round(lint_ms, 2),
        "analyze_ms": round(analyze_ms, 2),
        "export_total_ms": round(export_ms_sum, 2),
        "export_avg_ms": export_avg_ms,
        "total_latency_ms": stage_ms_total,
        "throughput_ops_per_sec": throughput_ops_per_sec,
        "supported_export_targets": len(supported_exports),
    }
