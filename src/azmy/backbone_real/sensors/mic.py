"""Microphone abstraction — v8.2 (Sovereign Tactical OS).

On Termux: uses termux-microphone-record (preferred).
On Linux/PC: uses sounddevice.
"""
from __future__ import annotations
import shutil
import subprocess
import os
import time


class Mic:
    """Simple microphone abstraction."""

    def __init__(self, sample_rate: int = 16000, duration: float = 1.0):
        self.sample_rate = sample_rate
        self.duration = duration
        self._termux = shutil.which("termux-microphone-record") is not None
        self._sd = None

    def open(self) -> bool:
        """Open the microphone. Returns True on success."""
        if self._termux:
            return True
        try:
            import sounddevice as sd
            self._sd = sd
            return True
        except ImportError:
            return False

    def read(self) -> bytes | None:
        """Read one buffer of audio (bytes)."""
        # 1. Termux (preferred)
        if self._termux:
            tmp = os.path.join(os.path.expanduser("~"), ".mic_recording.m4a")
            if os.path.exists(tmp):
                os.unlink(tmp)
            try:
                proc = subprocess.run(
                    ["termux-microphone-record", "-f", tmp, "-l", str(int(self.duration))],
                    check=True, capture_output=True, timeout=15
                )
                time.sleep(self.duration + 0.5)
                if os.path.exists(tmp):
                    with open(tmp, "rb") as f:
                        data = f.read()
                    os.unlink(tmp)
                    return data
                return None
            except Exception:
                return None
        # 2. sounddevice
        if self._sd is not None:
            try:
                import numpy as np
                data = self._sd.rec(int(self.sample_rate * self.duration), samplerate=self.sample_rate, channels=1)
                self._sd.wait()
                return data.tobytes()
            except Exception:
                return None
        return None

    def close(self) -> None:
        """Release the microphone."""
        self._sd = None
