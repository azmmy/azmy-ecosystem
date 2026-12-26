"""
Advanced Caching Strategies
استراتيجيات التخزين المؤقت المتقدمة: ذاكرة مؤقتة آمنة مع دعم TTL وحجم أقصى.
Zero external dependencies. Strictly lazy-loaded.
"""
import time
import threading
from typing import TypeVar, Any, Optional, Dict
from collections import OrderedDict

K = TypeVar('K')
V = TypeVar('V')

class TTLCache:
    def __init__(self, max_size: int = 1000, default_ttl_seconds: float = 60.0):
        self._max_size = max_size
        self._default_ttl = default_ttl_seconds
        self._cache: OrderedDict[K, Dict[str, Any]] = OrderedDict()
        self._lock = threading.RLock()

    def set(self, key: K, value: V, ttl_seconds: Optional[float] = None) -> None:
        with self._lock:
            if key in self._cache:
                self._cache.move_to_end(key)
            
            ttl = ttl_seconds if ttl_seconds is not None else self._default_ttl
            self._cache[key] = {
                "value": value,
                "expires_at": time.time() + ttl
            }
            self._evict_if_needed()

    def get(self, key: K) -> Optional[V]:
        with self._lock:
            if key not in self._cache:
                return None
            
            item = self._cache[key]
            if time.time() > item["expires_at"]:
                del self._cache[key]
                return None
            
            self._cache.move_to_end(key)
            return item["value"]

    def delete(self, key: K) -> bool:
        with self._lock:
            if key in self._cache:
                del self._cache[key]
                return True
            return False

    def clear_expired(self) -> int:
        with self._lock:
            current_time = time.time()
            expired_keys = [k for k, v in self._cache.items() if current_time > v["expires_at"]]
            for k in expired_keys:
                del self._cache[k]
            return len(expired_keys)

    def _evict_if_needed(self) -> None:
        while len(self._cache) > self._max_size:
            self._cache.popitem(last=False)

    @property
    def stats(self) -> dict:
        with self._lock:
            return {
                "current_size": len(self._cache),
                "max_size": self._max_size,
                "default_ttl_seconds": self._default_ttl
            }
