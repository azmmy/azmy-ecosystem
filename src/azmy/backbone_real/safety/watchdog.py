"""Hardware Fail-Safe Watchdog — v8.2 (Sovereign Tactical OS).

Monitors a hardware heartbeat. If it stops pinging for more than
timeout_ms, it triggers a callback and marks itself as 'triggered'.
"""
from __future__ import annotations
import time
import threading


class Watchdog:
    """Threaded watchdog with configurable timeout callback."""

    def __init__(self, timeout_ms: float = 100.0, on_timeout=None):
        self.timeout_s = timeout_ms / 1000.0
        self.on_timeout = on_timeout
        self._last_ping = time.monotonic()
        self._running = False
        self._thread = None
        self._timeout_triggered = False

    def ping(self) -> None:
        """Reset the watchdog timer."""
        self._last_ping = time.monotonic()

    def start(self) -> None:
        """Start monitoring in a background thread."""
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self) -> None:
        while self._running:
            if (time.monotonic() - self._last_ping) > self.timeout_s:
                self._timeout_triggered = True
                if self.on_timeout:
                    self.on_timeout()
                break
            time.sleep(0.01)

    def stop(self) -> None:
        """Stop monitoring."""
        self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.0)

    @property
    def triggered(self) -> bool:
        return self._timeout_triggered
