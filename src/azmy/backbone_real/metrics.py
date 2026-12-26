"""Cost/Time Tracking — مقاييس لكل استدعاء (v4.9).

يوفر:
- track(operation): context manager يُسجّل الوقت.
- get_last_metrics(): آخر MetricsRecord.
- _estimate_cost(): تقدير التكلفة (Gemini pricing).
"""
from __future__ import annotations

import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any, Generator


# Gemini pricing (per 1M tokens, تقريبي)
PRICING = {
    "gemini-3.5-flash-lite": {"input": 0.075, "output": 0.30},
    "gemini-3.8-flash": {"input": 0.30, "output": 1.20},
    "gemini-2.5-flash": {"input": 0.30, "output": 1.20},
}

DEFAULT_PRICING = {"input": 0.10, "output": 0.40}

import json
from pathlib import Path

METRICS_DIR = Path.home() / ".backbone"
METRICS_FILE = METRICS_DIR / "metrics.json"


@dataclass
class MetricsRecord:
    """سجل مقاييس لاستدعاء واحد."""
    operation: str
    model: str = ""
    duration_ms: float = 0.0
    tokens_in: int = 0
    tokens_out: int = 0
    cost_usd: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "operation": self.operation,
            "model": self.model,
            "duration_ms": round(self.duration_ms, 1),
            "tokens_in": self.tokens_in,
            "tokens_out": self.tokens_out,
            "cost_usd": round(self.cost_usd, 6),
        }


# آخر سجل
_last_metrics: MetricsRecord | None = None
_all_metrics: list[MetricsRecord] = []


def _estimate_cost(tokens_in: int, tokens_out: int, model: str) -> float:
    """تقدير التكلفة (USD)."""
    pricing = PRICING.get(model, DEFAULT_PRICING)
    return (tokens_in * pricing["input"] + tokens_out * pricing["output"]) / 1_000_000


def get_last_metrics() -> MetricsRecord | None:
    """آخر MetricsRecord (أو None)."""
    return _last_metrics


@contextmanager
def track(operation: str, model: str = "") -> Generator[MetricsRecord, None, None]:
    """Context manager يُسجّل الوقت + tokens + تكلفة."""
    global _last_metrics

    start = time.perf_counter()
    record = MetricsRecord(operation=operation, model=model)

    try:
        yield record
    finally:
        record.duration_ms = (time.perf_counter() - start) * 1000
        record.cost_usd = _estimate_cost(record.tokens_in, record.tokens_out, record.model)
        _last_metrics = record
        _all_metrics.append(record)
        try:
            _save_record(record)
        except Exception:
            pass  # metrics save must never break the caller


def aggregate() -> dict[str, Any]:
    """تجميع كل metrics (من الملف)."""
    records = _load_records()
    if not records:
        return {"count": 0, "total_duration_ms": 0, "total_tokens_in": 0,
                "total_tokens_out": 0, "total_cost_usd": 0.0, "by_operation": {}}

    by_op: dict[str, dict[str, Any]] = {}
    for r in records:
        op = r["operation"]
        if op not in by_op:
            by_op[op] = {"count": 0, "duration_ms": 0, "tokens_in": 0,
                         "tokens_out": 0, "cost_usd": 0.0}
        by_op[op]["count"] += 1
        by_op[op]["duration_ms"] += r["duration_ms"]
        by_op[op]["tokens_in"] += r["tokens_in"]
        by_op[op]["tokens_out"] += r["tokens_out"]
        by_op[op]["cost_usd"] += r["cost_usd"]

    return {
        "count": len(records),
        "total_duration_ms": sum(r["duration_ms"] for r in records),
        "total_tokens_in": sum(r["tokens_in"] for r in records),
        "total_tokens_out": sum(r["tokens_out"] for r in records),
        "total_cost_usd": sum(r["cost_usd"] for r in records),
        "by_operation": by_op,
    }

    by_op: dict[str, dict[str, Any]] = {}
    for r in _all_metrics:
        if r.operation not in by_op:
            by_op[r.operation] = {"count": 0, "duration_ms": 0, "tokens_in": 0,
                                   "tokens_out": 0, "cost_usd": 0.0}
        by_op[r.operation]["count"] += 1
        by_op[r.operation]["duration_ms"] += r.duration_ms
        by_op[r.operation]["tokens_in"] += r.tokens_in
        by_op[r.operation]["tokens_out"] += r.tokens_out
        by_op[r.operation]["cost_usd"] += r.cost_usd

    return {
        "count": len(_all_metrics),
        "total_duration_ms": sum(r.duration_ms for r in _all_metrics),
        "total_tokens_in": sum(r.tokens_in for r in _all_metrics),
        "total_tokens_out": sum(r.tokens_out for r in _all_metrics),
        "total_cost_usd": sum(r.cost_usd for r in _all_metrics),
        "by_operation": by_op,
    }


def reset() -> None:
    """مسح كل metrics."""
    global _last_metrics
    _all_metrics.clear()
    _last_metrics = None
    if METRICS_FILE.exists():
        METRICS_FILE.unlink()


def _save_record(record: MetricsRecord) -> None:
    """يُضيف record إلى METRICS_FILE."""
    METRICS_DIR.mkdir(exist_ok=True)
    data = []
    if METRICS_FILE.exists():
        try:
            with open(METRICS_FILE) as f:
                data = json.load(f)
        except Exception:
            data = []
    data.append(record.to_dict())
    with open(METRICS_FILE, "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _load_records() -> list[dict]:
    """يقرأ records من METRICS_FILE."""
    if not METRICS_FILE.exists():
        return []
    try:
        with open(METRICS_FILE) as f:
            return json.load(f)
    except Exception:
        return []


__all__ = ["MetricsRecord", "track", "get_last_metrics", "aggregate", "reset", "PRICING"]
