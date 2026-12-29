"""Lazy public sensors API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "Camera": "azmy.backbone_real.sensors.camera",
    "GPS": "azmy.backbone_real.sensors.gps",
    "IMU": "azmy.backbone_real.sensors.imu",
    "Mic": "azmy.backbone_real.sensors.mic",
    "ThermalCamera": "azmy.backbone_real.sensors.thermal_camera",
    "AcceleratedVision": "azmy.backbone_real.sensors.vision_accelerated",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
