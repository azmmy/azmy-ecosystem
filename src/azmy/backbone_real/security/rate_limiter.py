"""
Rate Limiter - محدد معدل الطلبات
يطبق خوارزمية Token Bucket للتحكم في معدل الطلبات.
Zero external dependencies. Thread-safe.
"""
import time
import threading
from typing import Dict, Optional, Tuple
from dataclasses import dataclass, field


@dataclass
class BucketState:
    tokens: float
    last_refill: float


class RateLimiter:
    """
    محدد معدل باستخدام Token Bucket Algorithm.
    آمن للمسارات المتعددة (Thread-safe).
    """

    def __init__(self, max_tokens: int = 10, refill_rate: float = 1.0):
        """
        max_tokens: السعة القصوى للدلو
        refill_rate: عدد الرموز المضافة في الثانية
        """
        self._max_tokens = max_tokens
        self._refill_rate = refill_rate
        self._buckets: Dict[str, BucketState] = {}
        self._lock = threading.Lock()

    def _refill(self, bucket: BucketState) -> None:
        """إعادة تعبئة الدلو بناءً على الوقت المنقضي"""
        now = time.time()
        elapsed = now - bucket.last_refill
        bucket.tokens = min(
            self._max_tokens,
            bucket.tokens + elapsed * self._refill_rate
        )
        bucket.last_refill = now

    def allow_request(self, client_id: str, tokens_required: int = 1) -> Tuple[bool, float]:
        """
        التحقق مما إذا كان الطلب مسموحاً.
        يُرجع: (مسموح, الوقت المتبقي حتى الرمز التالي)
        """
        with self._lock:
            if client_id not in self._buckets:
                self._buckets[client_id] = BucketState(
                    tokens=self._max_tokens,
                    last_refill=time.time()
                )

            bucket = self._buckets[client_id]
            self._refill(bucket)

            if bucket.tokens >= tokens_required:
                bucket.tokens -= tokens_required
                return True, 0.0
            else:
                # حساب الوقت اللازم لظهور رمز
                needed = tokens_required - bucket.tokens
                wait_time = needed / self._refill_rate
                return False, wait_time

    def get_remaining_tokens(self, client_id: str) -> float:
        """الحصول على عدد الرموز المتبقية لعميل"""
        with self._lock:
            if client_id not in self._buckets:
                return float(self._max_tokens)
            bucket = self._buckets[client_id]
            self._refill(bucket)
            return bucket.tokens

    def reset(self, client_id: str) -> bool:
        """إعادة تعيين دلو عميل"""
        with self._lock:
            if client_id in self._buckets:
                del self._buckets[client_id]
                return True
            return False

    def reset_all(self) -> int:
        """إعادة تعيين جميع الدلاء"""
        with self._lock:
            count = len(self._buckets)
            self._buckets.clear()
            return count

    @property
    def stats(self) -> Dict[str, any]:
        return {
            "active_clients": len(self._buckets),
            "max_tokens": self._max_tokens,
            "refill_rate": self._refill_rate
        }
