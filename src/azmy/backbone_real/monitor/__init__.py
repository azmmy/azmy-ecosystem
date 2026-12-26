"""Monitor module — live system state and quantitative performance metrics."""
from __future__ import annotations

from importlib import import_module as _import_module

_LAZY_EXPORTS: dict[str, tuple[str, str]] = {
    "collect": (".collector", "collect"),
    "render_text": (".dashboard", "render_text"),
    "render_json": (".dashboard", "render_json"),
    "compute_quantitative_metrics": ("..profiler.metrics", "compute_quantitative_metrics"),
}

__all__ = list(_LAZY_EXPORTS.keys())


def __getattr__(name: str):
    target = _LAZY_EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    mod = _import_module(target[0], package=__name__)
    value = getattr(mod, target[1])
    globals()[name] = value
    return value
