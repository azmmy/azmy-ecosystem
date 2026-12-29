"""Lazy public interfaces API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "CLIController": "azmy.backbone_real.interfaces.cli_controller",
    "RealtimeMonitor": "azmy.backbone_real.interfaces.realtime_monitor",
    "LiveDashboard": "azmy.backbone_real.interfaces.live_dashboard.dashboard_core",
    "SecureMetricsReader": "azmy.backbone_real.interfaces.live_dashboard.secure_reader",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
