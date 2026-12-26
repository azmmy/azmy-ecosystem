"""Core State — حافظة سياق المخ."""
from __future__ import annotations
import asyncio
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class SystemMode(str, Enum):
    """أوضاع تشغيل المخ."""
    IDLE = "idle"
    ACTIVE = "active"
    SAFE = "safe"


@dataclass
class CoreState:
    """حافظة الحالة العامة — async-safe."""
    mode: SystemMode = SystemMode.IDLE
    active_tasks: dict[str, Any] = field(default_factory=dict)
    history: list[dict] = field(default_factory=list)
    _lock: asyncio.Lock = field(default_factory=asyncio.Lock, repr=False)

    async def transition_to(self, mode: SystemMode) -> None:
        async with self._lock:
            self.mode = mode

    async def register_task(self, name: str, task: Any) -> None:
        async with self._lock:
            self.active_tasks[name] = task

    async def unregister_task(self, name: str) -> None:
        async with self._lock:
            self.active_tasks.pop(name, None)

    async def record(self, event: dict) -> None:
        async with self._lock:
            self.history.append(event)

    def is_idle(self) -> bool:
        return self.mode == SystemMode.IDLE and not self.active_tasks
