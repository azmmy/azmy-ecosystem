"""Zero-Copy Memory Mapped Shared Ring Buffer for Agent Communication."""
from __future__ import annotations
import json
import mmap
import os
import threading
from pathlib import Path
from typing import Any


class SharedMemoryBus:
    """Provides low-overhead IPC via mmap. NOTE: single-slot (write overwrites previous); not a ring buffer."""

    def __init__(self, name: str, size: int = 65536) -> None:
        if size <= 4:
            raise ValueError("Shared memory buffer size must be greater than 4 bytes.")
        self.name = name
        self.size = size
        self._lock = threading.RLock()
        self._closed = False
        ipc_dir = Path.home() / ".backbone_ipc"
        ipc_dir.mkdir(parents=True, exist_ok=True)
        self.shm_path = ipc_dir / f"backbone_ipc_{name}.mmap"

        fd = os.open(str(self.shm_path), os.O_CREAT | os.O_RDWR, 0o600)
        try:
            os.ftruncate(fd, size)
            self._mmap = mmap.mmap(fd, size, mmap.MAP_SHARED, mmap.PROT_READ | mmap.PROT_WRITE)
        finally:
            os.close(fd)

    def write_message(self, topic: str, payload: dict[str, Any]) -> int:
        data = json.dumps({"topic": topic, "payload": payload}).encode("utf-8")
        length = len(data)
        if length + 4 > self.size:
            raise ValueError("Message too large for shared memory buffer.")

        with self._lock:
            if self._closed:
                raise RuntimeError("SharedMemoryBus is closed.")
            self._mmap.seek(0)
            self._mmap.write(length.to_bytes(4, byteorder="big"))
            self._mmap.write(data)
            self._mmap.flush()
            return length

    def read_message(self) -> tuple[str, dict[str, Any]] | None:
        with self._lock:
            if self._closed:
                return None
            self._mmap.seek(0)
            length_bytes = self._mmap.read(4)
            if not length_bytes or len(length_bytes) < 4 or length_bytes == b"\x00\x00\x00\x00":
                return None
            length = int.from_bytes(length_bytes, byteorder="big")
            if length <= 0 or length + 4 > self.size:
                raise ValueError("Corrupted or out-of-bounds message length in shared memory buffer.")
            data = self._mmap.read(length)
            if len(data) < length:
                raise ValueError("Truncated message payload in shared memory buffer.")
            parsed = json.loads(data.decode("utf-8"))
            return parsed.get("topic", ""), parsed.get("payload", {})

    def close(self) -> None:
        with self._lock:
            self._closed = True
            try:
                self._mmap.close()
            except Exception:
                pass

    def unlink(self) -> None:
        self.close()
        with self._lock:
            try:
                if self.shm_path.exists():
                    self.shm_path.unlink()
            except Exception:
                pass
