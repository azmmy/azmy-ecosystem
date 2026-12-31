"""
Audit Logger - مسجل تدقيق أمني
يسجل الأحداث الأمنية بصيغة JSON مع checksum للتأكد من عدم التلاعب.
Zero external dependencies.
"""
import json
import hashlib
import threading
from typing import List, Dict, Any, Optional
from datetime import datetime
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class AuditEntry:
    event_id: str
    event_type: str
    actor_id: str
    action: str
    resource: str
    outcome: str  # success, failure, blocked
    details: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)
    checksum: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "actor_id": self.actor_id,
            "action": self.action,
            "resource": self.resource,
            "outcome": self.outcome,
            "details": self.details,
            "timestamp": self.timestamp.isoformat(),
            "checksum": self.checksum
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AuditEntry':
        return cls(
            event_id=data["event_id"],
            event_type=data["event_type"],
            actor_id=data["actor_id"],
            action=data["action"],
            resource=data["resource"],
            outcome=data["outcome"],
            details=data.get("details", {}),
            timestamp=datetime.fromisoformat(data["timestamp"]),
            checksum=data.get("checksum", "")
        )


class AuditLogger:
    """مسجل تدقيق أمني مع حماية من التلاعب عبر checksum"""

    def __init__(self):
        self._entries: List[AuditEntry] = []
        self._lock = threading.RLock()
        self._counter = 0

    def _generate_event_id(self) -> str:
        self._counter += 1
        return f"evt_{self._counter}_{int(datetime.now().timestamp() * 1000)}"

    def _compute_checksum(self, entry: AuditEntry) -> str:
        """حساب checksum للحدث"""
        payload = (
            f"{entry.event_id}|{entry.event_type}|{entry.actor_id}|"
            f"{entry.action}|{entry.resource}|{entry.outcome}|"
            f"{entry.timestamp.isoformat()}"
        )
        return hashlib.sha256(payload.encode()).hexdigest()[:16]

    def log(
        self,
        event_type: str,
        actor_id: str,
        action: str,
        resource: str,
        outcome: str,
        details: Optional[Dict[str, Any]] = None
    ) -> AuditEntry:
        """تسجيل حدث أمني"""
        if outcome not in ["success", "failure", "blocked"]:
            raise ValueError(f"Invalid outcome: {outcome}")

        with self._lock:
            entry = AuditEntry(
                event_id=self._generate_event_id(),
                event_type=event_type,
                actor_id=actor_id,
                action=action,
                resource=resource,
                outcome=outcome,
                details=details or {}
            )
            entry.checksum = self._compute_checksum(entry)
            self._entries.append(entry)
            return entry

    def verify_integrity(self) -> bool:
        """التحقق من سلامة جميع السجلات (عدم التلاعب)"""
        with self._lock:
            for entry in self._entries:
                expected = self._compute_checksum(entry)
                if entry.checksum != expected:
                    return False
            return True

    def get_entries(
        self,
        event_type: Optional[str] = None,
        actor_id: Optional[str] = None,
        outcome: Optional[str] = None,
        limit: int = 100
    ) -> List[AuditEntry]:
        """استرجاع السجلات مع فلترة"""
        with self._lock:
            result = []
            for entry in reversed(self._entries):
                if event_type and entry.event_type != event_type:
                    continue
                if actor_id and entry.actor_id != actor_id:
                    continue
                if outcome and entry.outcome != outcome:
                    continue
                result.append(entry)
                if len(result) >= limit:
                    break
            return result

    def export_json(self, path: Optional[str] = None) -> str:
        """تصدير السجلات بصيغة JSON"""
        with self._lock:
            data = [e.to_dict() for e in self._entries]
            json_str = json.dumps(data, indent=2, ensure_ascii=False)
            if path:
                Path(path).write_text(json_str, encoding="utf-8")
            return json_str

    @property
    def stats(self) -> Dict[str, Any]:
        with self._lock:
            total = len(self._entries)
            by_outcome = {}
            by_type = {}
            for e in self._entries:
                by_outcome[e.outcome] = by_outcome.get(e.outcome, 0) + 1
                by_type[e.event_type] = by_type.get(e.event_type, 0) + 1
            return {
                "total_entries": total,
                "by_outcome": by_outcome,
                "by_type": by_type,
                "integrity_ok": self.verify_integrity()
            }
