"""Deterministic, bounded decision log (no timestamps)."""
import itertools
from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class Event:
    seq: int
    kind: str
    data: Dict[str, Any]


class EventLog:
    def __init__(self, max_events: int = 10000):
        self._events: List[Event] = []
        self._max = max_events
        self._seq = itertools.count(1)

    def record(self, kind: str, **data: Any) -> Event:
        ev = Event(next(self._seq), kind, dict(data))
        self._events.append(ev)
        if len(self._events) > self._max:
            del self._events[0]
        return ev

    def events(self, kind: Optional[str] = None) -> List[Event]:
        return [e for e in self._events if kind is None or e.kind == kind]

    def __len__(self) -> int:
        return len(self._events)
