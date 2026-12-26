"""Zero-Copy ring buffer for real-time frames — v8.2.

Fixed-size deque. When full, oldest frame is overwritten (FIFO drop).
Thread-safe push/pop. Frame references are returned as-is (no copy).
"""
from __future__ import annotations
from collections import deque
from threading import Lock
from typing import Any


class RingBuffer:
    """Fixed-size ring buffer with thread-safe push/pop."""

    def __init__(self, maxlen: int = 30):
        if maxlen <= 0:
            raise ValueError("maxlen must be > 0")
        self.maxlen = maxlen
        self._buf: deque[Any] = deque(maxlen=maxlen)
        self._lock = Lock()
        self._dropped = 0

    def push(self, frame: Any) -> bool:
        """Push a frame. Returns True if dropped an old frame."""
        with self._lock:
            will_drop = len(self._buf) == self.maxlen
            if will_drop:
                self._dropped += 1
            self._buf.append(frame)
            return will_drop

    def pop(self) -> Any:
        """Pop oldest frame (or None)."""
        with self._lock:
            return self._buf.popleft() if self._buf else None

    def peek(self) -> Any:
        """Peek oldest frame without popping."""
        with self._lock:
            return self._buf[0] if self._buf else None

    def size(self) -> int:
        with self._lock:
            return len(self._buf)

    def dropped(self) -> int:
        with self._lock:
            return self._dropped

    def clear(self) -> None:
        with self._lock:
            self._buf.clear()
            self._dropped = 0
