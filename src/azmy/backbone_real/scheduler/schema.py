"""الجدولة — نوع السجل والتحقق."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class ScheduleType(str, Enum):
    """أنواع الجدولة المدعومة."""
    DAILY = "daily"
    INTERVAL = "interval"
    ON_BOOT = "on_boot"


@dataclass
class ScheduleEntry:
    """سجل جدولة واحد."""
    id: str
    task: str
    type: ScheduleType
    at: str = ""
    interval_seconds: int = 0
    enabled: bool = True
    last_run: str = ""
    next_run: str = ""
    extra: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, d: dict) -> "ScheduleEntry":
        return cls(
            id=d.get("id", ""),
            task=d.get("task", ""),
            type=ScheduleType(d.get("type", "daily")),
            at=d.get("at", ""),
            interval_seconds=int(d.get("interval_seconds", 0)),
            enabled=bool(d.get("enabled", True)),
            last_run=d.get("last_run", ""),
            next_run=d.get("next_run", ""),
            extra={k: v for k, v in d.items()
                   if k not in {"id", "task", "type", "at", "interval_seconds",
                                "enabled", "last_run", "next_run"}},
        )

    def to_dict(self) -> dict:
        d = {
            "id": self.id,
            "task": self.task,
            "type": self.type.value,
            "at": self.at,
            "interval_seconds": self.interval_seconds,
            "enabled": self.enabled,
            "last_run": self.last_run,
            "next_run": self.next_run,
        }
        d.update(self.extra)
        return d

    def compute_next_run(self, now: datetime | None = None) -> str:
        """يحسب وقت التشغيل القادم."""
        from datetime import timedelta
        now = now or datetime.now()
        if not self.enabled:
            return ""
        if self.type == ScheduleType.ON_BOOT:
            return now.isoformat(timespec="seconds")
        if self.type == ScheduleType.INTERVAL:
            if not self.last_run:
                return now.isoformat(timespec="seconds")
            last = datetime.fromisoformat(self.last_run)
            return (last + timedelta(seconds=self.interval_seconds)).isoformat(timespec="seconds")
        if self.type == ScheduleType.DAILY:
            h, m = (int(x) for x in self.at.split(":"))
            target = now.replace(hour=h, minute=m, second=0, microsecond=0)
            if target <= now:
                target += timedelta(days=1)
            return target.isoformat(timespec="seconds")
        return ""
