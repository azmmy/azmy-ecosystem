"""Self-monitoring AuditKernel that starts automatically on initialization."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List

from .base import BaseKernel


@dataclass
class AuditEvent:
    timestamp: str
    category: str
    action: str
    status: str
    detail: str = ""


class AuditKernel(BaseKernel):
    """Autonomous auditing, safety, and self-healing kernel."""

    name: str = "audit"

    def __init__(self, auto_start: bool = True) -> None:
        super().__init__()
        self._active: bool = False
        self._events: List[AuditEvent] = []
        if auto_start:
            self.start()

    def start(self) -> None:
        if not self._active:
            self._active = True
            self._loaded = True
            self.record("lifecycle", "audit_kernel_start", "ok", "AuditKernel active from boot")

    def record(self, category: str, action: str, status: str = "ok", detail: str = "") -> AuditEvent:
        if not self._active:
            self.start()
        ev = AuditEvent(
            timestamp=datetime.now(timezone.utc).isoformat(),
            category=category,
            action=action,
            status=status,
            detail=detail,
        )
        self._events.append(ev)
        return ev

    def inspect_text(self, text: str, source: str = "input") -> Dict[str, Any]:
        """Lightweight self-check on text inputs/outputs without eager heavy imports."""
        cleaned = (text or "").strip()
        suspicious_markers = ("<script", "rm -rf", "drop table", "exec(", "eval(")
        lowered = cleaned.lower()
        flagged = [m for m in suspicious_markers if m in lowered]
        verdict = "flagged" if flagged else "clean"
        self.record("security", f"inspect_{source}", verdict, f"markers={flagged}")
        return {
            "source": source,
            "verdict": verdict,
            "flagged_markers": flagged,
            "length": len(cleaned),
        }

    def events(self) -> List[Dict[str, Any]]:
        return [
            {
                "timestamp": e.timestamp,
                "category": e.category,
                "action": e.action,
                "status": e.status,
                "detail": e.detail,
            }
            for e in self._events
        ]

    def status(self) -> Dict[str, Any]:
        return {
            "kernel": self.name,
            "active": self._active,
            "loaded": self._loaded,
            "events_count": len(self._events),
        }
