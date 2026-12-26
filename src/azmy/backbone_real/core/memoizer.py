"""
Lightweight Memoization Engine.
Caches function results with strict TTL using built-in hashlib and json.
Zero external dependencies. Strictly lazy-loaded.
"""
import hashlib
import json
import time
from pathlib import Path
from typing import Any, Callable, Dict, Optional
from functools import wraps

class Memoizer:
    """File-based memoization engine with Time-To-Live (TTL) support."""
    
    def __init__(self, cache_dir: str = ".backbone_cache", default_ttl: int = 3600):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.default_ttl = default_ttl
        self._cache: Dict[str, Any] = self._load_cache()

    def _load_cache(self) -> Dict[str, Any]:
        cache_file = self.cache_dir / "cache.json"
        if cache_file.exists():
            try:
                return json.loads(cache_file.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                return {}
        return {}

    def _save_cache(self) -> None:
        cache_file = self.cache_dir / "cache.json"
        try:
            cache_file.write_text(json.dumps(self._cache, ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass # Fail silently to avoid breaking the main application

    def _generate_key(self, func_name: str, args: tuple, kwargs: dict) -> str:
        key_data = f"{func_name}:{args}:{sorted(kwargs.items())}"
        return hashlib.sha256(key_data.encode("utf-8")).hexdigest()

    def get(self, key: str) -> Optional[Any]:
        """Retrieves a value from cache if it exists and is not expired."""
        if key in self._cache:
            entry = self._cache[key]
            if time.time() < entry["expires_at"]:
                return entry["value"]
            else:
                del self._cache[key] # Clean up expired entry
                self._save_cache()
        return None

    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Stores a value in cache with a specific TTL."""
        expires_at = time.time() + (ttl if ttl is not None else self.default_ttl)
        self._cache[key] = {"value": value, "expires_at": expires_at}
        self._save_cache()

    def clear(self) -> None:
        """Clears the entire cache."""
        self._cache = {}
        cache_file = self.cache_dir / "cache.json"
        if cache_file.exists():
            cache_file.unlink()

    def cached(self, ttl: Optional[int] = None) -> Callable:
        """Decorator to memoize a function's return value."""
        def decorator(func: Callable) -> Callable:
            @wraps(func)
            def wrapper(*args, **kwargs):
                try:
                    key = self._generate_key(func.__name__, args, kwargs)
                except TypeError:
                    # Fallback for unhashable arguments (e.g., dicts/lists)
                    key = self._generate_key(func.__name__, str(args), str(kwargs))
                
                cached_value = self.get(key)
                if cached_value is not None:
                    return cached_value
                
                result = func(*args, **kwargs)
                self.set(key, result, ttl)
                return result
            return wrapper
        return decorator

# Default global memoizer instance
memoizer = Memoizer()
