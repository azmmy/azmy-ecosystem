"""Lazy public stream API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "FrameDropper": "azmy.backbone_real.stream.frame_dropper",
    "LatencyMonitor": "azmy.backbone_real.stream.latency_monitor",
    "RingBuffer": "azmy.backbone_real.stream.ring_buffer",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
