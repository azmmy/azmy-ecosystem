"""AssetStore — SQLite + مجلدات مصنّفة + إزالة تكرار بـ SHA-256."""
from __future__ import annotations
import hashlib
import mimetypes
import shutil
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Optional

SCHEMA = """
CREATE TABLE IF NOT EXISTS assets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    path TEXT NOT NULL,
    category TEXT NOT NULL,
    hash TEXT NOT NULL,
    size INTEGER NOT NULL,
    mime TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(name, hash)
);
CREATE TABLE IF NOT EXISTS tags (
    asset_id INTEGER NOT NULL REFERENCES assets(id) ON DELETE CASCADE,
    tag TEXT NOT NULL,
    PRIMARY KEY (asset_id, tag)
);
CREATE INDEX IF NOT EXISTS ix_assets_cat ON assets(category);
CREATE INDEX IF NOT EXISTS ix_assets_name ON assets(name);
CREATE INDEX IF NOT EXISTS ix_tags_tag ON tags(tag);
"""

_CATS = {
    "image": {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".svg", ".heic"},
    "audio": {".wav", ".mp3", ".ogg", ".flac", ".m4a", ".aac", ".opus"},
    "text":  {".txt", ".md", ".json", ".yaml", ".yml", ".csv", ".html", ".xml", ".log"},
}

_SELECT = ("SELECT a.*, GROUP_CONCAT(t.tag, CHAR(9)) AS tags FROM assets a "
           "LEFT JOIN tags t ON t.asset_id = a.id ")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class AssetStore:
    def __init__(self, workspace: Path):
        self.workspace = Path(workspace)
        self.root = self.workspace / "assets"
        self.db_path = self.workspace / "db" / "assets.sqlite3"
        self.recycle = self.workspace / "recycle"
        for p in (self.root, self.db_path.parent, self.recycle):
            p.mkdir(parents=True, exist_ok=True)
        with self._conn() as c:
            c.executescript(SCHEMA)

    @contextmanager
    def _conn(self) -> Iterator[sqlite3.Connection]:
        c = sqlite3.connect(str(self.db_path))
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys = ON")
        try:
            yield c
            c.commit()
        finally:
            c.close()

    @staticmethod
    def _clean_name(name: str) -> str:
        if not name or not name.strip():
            raise ValueError("empty_name")
        p = Path(name)
        if p.is_absolute() or ".." in p.parts:
            raise ValueError(f"unsafe_name:{name!r}")
        return p.name

    @staticmethod
    def _category(name: str, mime: Optional[str]) -> str:
        ext = Path(name).suffix.lower()
        for cat, exts in _CATS.items():
            if ext in exts:
                return cat
        if mime:
            if mime.startswith("image/"):
                return "image"
            if mime.startswith("audio/"):
                return "audio"
            if mime.startswith("text/"):
                return "text"
        return "other"

    def _target(self, name: str, category: str) -> Path:
        day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        t = self.root / category / day / name
        if not t.exists():
            return t
        i, stem, suf = 1, t.stem, t.suffix
        while True:
            cand = t.with_name(f"{stem}_{i}{suf}")
            if not cand.exists():
                return cand
            i += 1

    @staticmethod
    def _hydrate(row: dict, *, deduplicated: bool, override_tags: Optional[list[str]] = None) -> dict[str, Any]:
        d = dict(row)
        tags = override_tags
        if tags is None:
            raw = d.get("tags")
            tags = [t for t in str(raw).split("\x09") if t] if raw else []
        return {
            "id": d["id"], "name": d["name"], "path": d["path"],
            "category": d["category"], "hash": d["hash"], "size": d["size"],
            "mime": d.get("mime"), "tags": list(tags),
            "created_at": d["created_at"], "deduplicated": deduplicated,
        }

    def save(self, *, name: str, content: bytes, tags: Optional[list[str]] = None,
             mime: Optional[str] = None) -> dict[str, Any]:
        name = self._clean_name(name)
        if not isinstance(content, (bytes, bytearray)):
            raise TypeError("content must be bytes")
        tags = list(dict.fromkeys(tags or []))
        if mime is None:
            mime, _ = mimetypes.guess_type(name)
        category = self._category(name, mime)
        digest = hashlib.sha256(content).hexdigest()

        with self._conn() as c:
            hit = c.execute("SELECT id FROM assets WHERE hash = ? AND name = ?", (digest, name)).fetchone()
            if hit:
                aid = hit["id"]
                clean_tags = [t for t in tags if t]
                if clean_tags:
                    for t in clean_tags:
                        c.execute("INSERT OR IGNORE INTO tags(asset_id, tag) VALUES (?, ?)", (aid, t))
                    c.execute("UPDATE assets SET updated_at = ? WHERE id = ?", (_now(), aid))
                row = c.execute(_SELECT + "WHERE a.id = ? GROUP BY a.id", (aid,)).fetchone()
                return self._hydrate(row, deduplicated=True)

            target = self._target(name, category)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)

            now = _now()
            cur = c.execute(
                "INSERT INTO assets(name, path, category, hash, size, mime, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (name, str(target), category, digest, len(content), mime, now, now))
            aid = cur.lastrowid
            for t in tags:
                if t:
                    c.execute("INSERT OR IGNORE INTO tags(asset_id, tag) VALUES (?, ?)", (aid, t))
            row = c.execute(_SELECT + "WHERE a.id = ? GROUP BY a.id", (aid,)).fetchone()
            return self._hydrate(row, deduplicated=False, override_tags=tags)

    def add_tags(self, asset_id: int, tags: list[str]) -> list[str]:
        with self._conn() as c:
            if not c.execute("SELECT 1 FROM assets WHERE id = ?", (int(asset_id),)).fetchone():
                raise KeyError(f"asset_not_found:{asset_id}")
            for t in tags:
                if t:
                    c.execute("INSERT OR IGNORE INTO tags(asset_id, tag) VALUES (?, ?)", (int(asset_id), t))
            c.execute("UPDATE assets SET updated_at = ? WHERE id = ?", (_now(), int(asset_id)))
            rows = c.execute("SELECT tag FROM tags WHERE asset_id = ? ORDER BY tag", (int(asset_id),)).fetchall()
            return [r["tag"] for r in rows]

    def get(self, asset_id: int) -> Optional[dict[str, Any]]:
        with self._conn() as c:
            row = c.execute(_SELECT + "WHERE a.id = ? GROUP BY a.id", (int(asset_id),)).fetchone()
            return self._hydrate(row, deduplicated=False) if row else None

    def search(self, *, tag: Optional[str] = None, category: Optional[str] = None,
               name_contains: Optional[str] = None, limit: int = 50) -> list[dict[str, Any]]:
        where, params = [], []
        if tag:
            where.append("EXISTS (SELECT 1 FROM tags WHERE asset_id = a.id AND tag = ?)")
            params.append(tag)
        if category:
            where.append("a.category = ?")
            params.append(category)
        if name_contains:
            where.append("a.name LIKE ?")
            params.append(f"%{name_contains}%")
        sql = _SELECT + ("WHERE " + " AND ".join(where) + " " if where else "")
        sql += "GROUP BY a.id ORDER BY a.created_at DESC LIMIT ?"
        params.append(int(limit))
        with self._conn() as c:
            return [self._hydrate(r, deduplicated=False) for r in c.execute(sql, params).fetchall()]

    def delete(self, asset_id: int) -> bool:
        with self._conn() as c:
            row = c.execute("SELECT * FROM assets WHERE id = ?", (int(asset_id),)).fetchone()
            if not row:
                return False
            src = Path(row["path"])
            if src.exists():
                dest = self.recycle / f"{row['id']}_{src.name}"
                try:
                    src.rename(dest)
                except OSError:
                    shutil.move(str(src), str(dest))
            c.execute("DELETE FROM assets WHERE id = ?", (row["id"],))
            return True
