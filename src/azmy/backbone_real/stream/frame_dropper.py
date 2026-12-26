"""Drop frames under load — v8.2.

Drops frames when the buffer is above a threshold.
Used to prevent memory bloat in real-time streams.
"""
from __future__ import annotations


class FrameDropper:
    """Decide whether to drop a frame based on buffer pressure."""

    def __init__(self, threshold_ratio: float = 0.8):
        if not 0.0 < threshold_ratio <= 1.0:
            raise ValueError("threshold_ratio must be in (0, 1]")
        self.threshold_ratio = threshold_ratio
        self.dropped_count = 0
        self.kept_count = 0

    def should_drop(self, current_size: int, max_size: int) -> bool:
        """Return True if the frame should be dropped."""
        if max_size <= 0:
            return True
        ratio = current_size / max_size
        drop = ratio >= self.threshold_ratio
        if drop:
            self.dropped_count += 1
        else:
            self.kept_count += 1
        return drop

    def reset(self) -> None:
        self.dropped_count = 0
        self.kept_count = 0
