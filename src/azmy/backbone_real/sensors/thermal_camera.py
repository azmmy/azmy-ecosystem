"""Thermal Camera — v9.0 (Tactical HAL).

On Android/Termux: uses termux-camera-photo (if thermal camera available).
On Linux/PC: placeholder (no hardware).
On Edge devices: uses vendor SDK (FLIR, Seek, etc.) — via abstraction.
"""
from __future__ import annotations
import shutil
import subprocess
import os


class ThermalCamera:
    """Thermal camera abstraction."""

    def __init__(self, resolution: str = "640x480", fps: int = 9):
        self.resolution = resolution
        self.fps = fps
        self._termux = shutil.which("termux-camera-photo") is not None
        self._vendor_sdk = None

    def open(self) -> bool:
        """Open thermal camera."""
        # 1. Termux (if thermal camera is the default)
        if self._termux:
            return True
        # 2. Vendor SDK (FLIR, Seek)
        try:
            import flir_sdk  # placeholder
            self._vendor_sdk = flir_sdk
            return True
        except ImportError:
            return False

    def read(self) -> bytes | None:
        """Read one thermal frame (raw bytes)."""
        if self._termux:
            tmp = os.path.join(os.path.expanduser("~"), ".thermal_frame.jpg")
            if os.path.exists(tmp):
                os.unlink(tmp)
            try:
                subprocess.run(
                    ["termux-camera-photo", "-c", "1", tmp],  # camera 1 (thermal)
                    check=True, capture_output=True, timeout=15
                )
                if os.path.exists(tmp):
                    with open(tmp, "rb") as f:
                        data = f.read()
                    os.unlink(tmp)
                    return data
                return None
            except Exception:
                return None
        if self._vendor_sdk is not None:
            try:
                return self._vendor_sdk.capture_thermal()
            except Exception:
                return None
        return None

    def temperature_at(self, x: int, y: int) -> float | None:
        """Get temperature at (x, y) — vendor SDK only."""
        if self._vendor_sdk is not None:
            try:
                return self._vendor_sdk.get_temperature(x, y)
            except Exception:
                return None
        return None

    def close(self) -> None:
        """Release camera."""
        self._vendor_sdk = None
