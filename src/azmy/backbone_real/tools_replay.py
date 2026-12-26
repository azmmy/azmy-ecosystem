"""backbone replay — read audit trail and replay events."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path


def _find_session(session_id: str, audit_dir: Path) -> Path | None:
    """Find audit session file by session_id."""
    candidates = [
        audit_dir / f"{session_id}.json",
        audit_dir / f"{session_id}.jsonl",
        audit_dir / session_id,
    ]
    for c in candidates:
        if c.exists():
            return c
    return None


def _merkle_root(events: list[dict]) -> str:
    """Compute Merkle root from events (best-effort)."""
    if not events:
        return "0" * 64
    hashes = []
    for e in events:
        try:
            blob = json.dumps(e, sort_keys=True, ensure_ascii=False).encode("utf-8")
            hashes.append(hashlib.sha256(blob).hexdigest())
        except Exception:
            hashes.append("0" * 64)
    while len(hashes) > 1:
        new_hashes = []
        for i in range(0, len(hashes), 2):
            h1 = hashes[i]
            h2 = hashes[i + 1] if i + 1 < len(hashes) else hashes[i]
            combined = (h1 + h2).encode("utf-8")
            new_hashes.append(hashlib.sha256(combined).hexdigest())
        hashes = new_hashes
    return hashes[0]


def replay(session_id: str, audit_dir: Path | None = None) -> dict:
    """Load and replay an audit session. Returns dict with events."""
    if audit_dir is None:
        audit_dir = Path("audit")
    path = _find_session(session_id, audit_dir)
    if path is None:
        return {"error": f"session not found: {session_id}"}

    try:
        raw = path.read_text(encoding="utf-8")
        if path.suffix == ".jsonl":
            events = [json.loads(line) for line in raw.split("\n") if line.strip()]
        else:
            data = json.loads(raw)
            events = data if isinstance(data, list) else data.get("events", [])
    except Exception as e:
        return {"error": f"cannot parse session: {e}"}

    root = _merkle_root(events)
    return {
        "session_id": session_id,
        "path": str(path),
        "events": events,
        "count": len(events),
        "merkle_root": root,
    }
