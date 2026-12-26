"""IMU/GPS abstraction — v8.2 (Sovereign Tactical OS).

On Android/Termux: uses termux-sensor + termux-location.
On Linux/PC: placeholder (no hardware).
"""
from __future__ import annotations
import json
import subprocess
import shutil


class IMU:
    """Simple IMU/GPS abstraction."""

    def __init__(self, sensors: list[str] | None = None):
        self.sensors = sensors or ["accelerometer", "gyroscope", "magnetometer"]

    def read(self) -> dict:
        """Read sensor values (dict)."""
        result = {}
        if shutil.which("termux-sensor"):
            for sensor in self.sensors:
                try:
                    out = subprocess.run(
                        ["termux-sensor", "-s", sensor, "-n", "1"],
                        check=True, capture_output=True, text=True, timeout=5
                    )
                    result[sensor] = json.loads(out.stdout)
                except Exception:
                    result[sensor] = None
        return result

    def location(self) -> dict | None:
        """Read GPS location (dict)."""
        if shutil.which("termux-location"):
            try:
                out = subprocess.run(
                    ["termux-location", "-p", "gps"],
                    check=True, capture_output=True, text=True, timeout=10
                )
                return json.loads(out.stdout)
            except Exception:
                return None
        return None
