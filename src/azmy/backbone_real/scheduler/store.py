"""الجدولة — حفظ وقراءة schedule_manifest.json."""
from __future__ import annotations
import json
from pathlib import Path
from .schema import ScheduleEntry


class ScheduleStore:
    """مخزن جدول المواعيد — ملف JSON واحد."""

    def __init__(self, root: Path | None = None):
        self.root = root or (Path.home() / "backbone-schedule")
        self.manifest = self.root / "schedule_manifest.json"

    def _ensure_dir(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True)

    def load(self) -> list[ScheduleEntry]:
        """قراءة كل السجلات."""
        if not self.manifest.is_file():
            return []
        try:
            data = json.loads(self.manifest.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return []
        if not isinstance(data, dict):
            return []
        entries = data.get("entries", [])
        if not isinstance(entries, list):
            return []
        out: list[ScheduleEntry] = []
        for d in entries:
            if isinstance(d, dict):
                try:
                    out.append(ScheduleEntry.from_dict(d))
                except (ValueError, KeyError):
                    continue
        return out

    def save(self, entries: list[ScheduleEntry]) -> None:
        """كتابة كل السجلات (ذرّي عبر ملف مؤقت)."""
        self._ensure_dir()
        payload = {
            "version": 1,
            "entries": [e.to_dict() for e in entries],
        }
        tmp = self.manifest.with_suffix(".json.tmp")
        tmp.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        tmp.replace(self.manifest)

    def add(self, entry: ScheduleEntry) -> None:
        entries = self.load()
        if any(e.id == entry.id for e in entries):
            raise ValueError(f"معرّف مكرر: {entry.id}")
        entries.append(entry)
        self.save(entries)

    def remove(self, entry_id: str) -> bool:
        entries = self.load()
        filtered = [e for e in entries if e.id != entry_id]
        if len(filtered) == len(entries):
            return False
        self.save(filtered)
        return True

    def update(self, entry: ScheduleEntry) -> bool:
        entries = self.load()
        for i, e in enumerate(entries):
            if e.id == entry.id:
                entries[i] = entry
                self.save(entries)
                return True
        return False
