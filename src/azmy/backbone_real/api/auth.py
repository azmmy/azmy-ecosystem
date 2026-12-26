"""مصادقة وتحكم في معدل الطلبات (OAuth2 Bearer + Rate Limiting)."""
from __future__ import annotations
import hashlib
import secrets
import time
import threading
from typing import Dict, Optional, Tuple
from collections import defaultdict


class TokenStore:
    """مخزن رموز المصادقة (في الذاكرة للإنتاج المبكر)."""
    
    def __init__(self):
        self._tokens: Dict[str, Dict] = {}
        self._lock = threading.RLock()
    
    def create_token(self, name: str, scopes: list = None) -> str:
        """إنشاء رمز جديد."""
        token = secrets.token_urlsafe(32)
        with self._lock:
            self._tokens[token] = {
                "name": name,
                "scopes": scopes or ["read", "execute"],
                "created_at": time.time(),
                "last_used": None,
            }
        return token
    
    def validate(self, token: str) -> Optional[Dict]:
        """التحقق من رمز وإرجاع بياناته أو None."""
        with self._lock:
            info = self._tokens.get(token)
            if info:
                info["last_used"] = time.time()
            return info


class RateLimiter:
    """محدد معدل الطلبات (Token Bucket بسيط)."""
    
    def __init__(self, max_requests: int = 100, window_seconds: int = 60):
        self._max = max_requests
        self._window = window_seconds
        self._buckets: Dict[str, list] = defaultdict(list)
        self._lock = threading.RLock()
    
    def allow(self, token: str) -> Tuple[bool, Dict]:
        """التحقق من السماح بالطلب."""
        now = time.time()
        with self._lock:
            bucket = self._buckets[token]
            # تنظيف النوافذ القديمة
            self._buckets[token] = [t for t in bucket if now - t < self._window]
            current = len(self._buckets[token])
            
            if current >= self._max:
                retry_after = self._window - (now - bucket[0])
                return False, {"retry_after": round(retry_after, 1), "limit": self._max}
            
            self._buckets[token].append(now)
            return True, {"remaining": self._max - current - 1, "limit": self._max}


# Singleton instances
_global_tokens = TokenStore()
_global_limiter = RateLimiter()

def get_token_store() -> TokenStore:
    return _global_tokens

def get_rate_limiter() -> RateLimiter:
    return _global_limiter
