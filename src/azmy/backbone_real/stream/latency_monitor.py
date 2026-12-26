"""Latency monitor — v8.2.

Tracks latency of stream operations (rolling average).
Alerts if latency exceeds a threshold.
"""
from __future__ import annotations
import time
from collections import deque


class LatencyMonitor:
    """Rolling-window latency monitor."""

    def __init__(self, window: int = 30, threshold_ms: float = 100.0):
        self.window = window
        self.threshold_ms = threshold_ms
        self._samples: deque[float] = deque(maxlen=window)
        self._t0: float | None = None
        self.alerts = 0

    def start(self) -> None:
        self._t0 = time.perf_counter()

    def stop(self) -> float:
        """Stop timer, record sample, return elapsed ms."""
        if self._t0 is None:
            return 0.0
        elapsed_ms = (time.perf_counter() - self._t0) * 1000.0
        self._t0 = None
        self._samples.append(elapsed_ms)
        if elapsed_ms > self.threshold_ms:
            self.alerts += 1
        return elapsed_ms

    def avg_ms(self) -> float:
        if not self._samples:
            return 0.0
        return sum(self._samples) / len(self._samples)

    def max_ms(self) -> float:
        return max(self._samples) if self._samples else 0.0

    def reset(self) -> None:
        self._samples.clear()
        self.alerts = 0
        self._t0 = None
