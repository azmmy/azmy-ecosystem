"""Comprehensive Caching System.

Layers:
- Compiler Cache (file-based): compute_hash, get_cached, set_cached, delete_cached, clear_cache
- LRUCache (in-memory, general purpose): get/set with project:topic key + TTL
- SemanticCache (meaning-based): imported from .semantic_cache
"""
from __future__ import annotations

import hashlib
import json
import time
import threading
from collections import OrderedDict
from pathlib import Path
from typing import Any, Dict, Optional

from .semantic_cache import SemanticCache, CacheEntry


# ═══════════════════════════════════════════════════════════════
# Compiler Cache (file-based) — names match gpu.codegen imports
# ═══════════════════════════════════════════════════════════════

CACHE_DIR = Path(__file__).parent.parent.parent / ".cache" / "compiler"


def _ensure_cache_dir() -> None:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)


def compute_hash(data: Any) -> str:
    if isinstance(data, (dict, list)):
        data = json.dumps(data, sort_keys=True, default=str).encode("utf-8")
    elif isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def get_cached(key: str) -> Optional[str]:
    _ensure_cache_dir()
    cache_file = CACHE_DIR / f"{key}.cache"
    if cache_file.exists():
        return cache_file.read_text(encoding="utf-8")
    return None


def set_cached(key: str, content: str) -> Path:
    _ensure_cache_dir()
    cache_file = CACHE_DIR / f"{key}.cache"
    cache_file.write_text(content, encoding="utf-8")
    return cache_file


def delete_cached(key: str) -> bool:
    cache_file = CACHE_DIR / f"{key}.cache"
    if cache_file.exists():
        cache_file.unlink()
        return True
    return False


def clear_cache() -> int:
    """مسح جميع ملفات الـ compiler cache وإرجاع عدد الملفات المحذوفة."""
    count = 0
    if CACHE_DIR.exists():
        for f in CACHE_DIR.glob("*.cache"):
            f.unlink()
            count += 1
    return count


# Backward-compatible alias
save_cache = set_cached


# ═══════════════════════════════════════════════════════════════
# LRUCache (in-memory, general purpose)
# ═══════════════════════════════════════════════════════════════

class LRUCache:
    def __init__(self, max_size: int = 100, ttl_seconds: float = 3600.0):
        self._cache: "OrderedDict[str, Dict[str, Any]]" = OrderedDict()
        self._max_size = max_size
        self._ttl = ttl_seconds
        self._lock = threading.RLock()

    @staticmethod
    def _make_key(project: str, topic: str) -> str:
        return f"{project}:{topic}"

    def get(self, project: str, topic: str) -> Optional[Any]:
        with self._lock:
            key = self._make_key(project, topic)
            if key in self._cache:
                entry = self._cache[key]
                if time.time() - entry["created_at"] < self._ttl:
                    self._cache.move_to_end(key)
                    return entry["value"]
                del self._cache[key]
            return None

    def set(self, project: str, topic: str, value: Any) -> None:
        with self._lock:
            key = self._make_key(project, topic)
            if key in self._cache:
                self._cache.move_to_end(key)
            elif len(self._cache) >= self._max_size:
                self._cache.popitem(last=False)
            self._cache[key] = {"value": value, "created_at": time.time()}

    def clear(self) -> None:
        with self._lock:
            self._cache.clear()

    def stats(self) -> Dict[str, Any]:
        with self._lock:
            return {"size": len(self._cache), "max_size": self._max_size, "ttl": self._ttl}


# Singleton — name matches test expectations
_CACHE_SINGLETON: Optional[LRUCache] = None


def get_cache() -> LRUCache:
    global _CACHE_SINGLETON
    if _CACHE_SINGLETON is None:
        _CACHE_SINGLETON = LRUCache()
    return _CACHE_SINGLETON


__all__ = [
    "SemanticCache", "CacheEntry",
    "LRUCache", "get_cache",
    "compute_hash", "CACHE_DIR", "clear_cache",
    "get_cached", "set_cached", "delete_cached", "save_cache",
]
__version__ = "1.0.0"
