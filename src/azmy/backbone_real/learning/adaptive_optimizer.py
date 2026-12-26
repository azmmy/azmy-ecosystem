"""
Adaptive Optimizer - المحسن التكيفي
يستخدم المتوسط المتحرك الأسي (EMA) لتعديل الأوزان أو العتبات بناءً على البيانات الجديدة.
Zero external dependencies. Thread-safe.
"""
import threading
from typing import Dict

class AdaptiveOptimizer:
    def __init__(self, alpha: float = 0.3):
        """
        alpha: عامل التنعيم (0 < alpha <= 1). قيم أعلى تعطي وزناً أكبر للبيانات الحديثة.
        """
        if not (0 < alpha <= 1):
            raise ValueError("alpha must be between 0 and 1")
        self._alpha = alpha
        self._values: Dict[str, float] = {}
        self._lock = threading.Lock()

    def update(self, key: str, new_value: float) -> float:
        with self._lock:
            if key not in self._values:
                self._values[key] = new_value
            else:
                self._values[key] = (self._alpha * new_value) + ((1 - self._alpha) * self._values[key])
            return self._values[key]

    def get(self, key: str, default: float = 0.0) -> float:
        with self._lock:
            return self._values.get(key, default)

    def reset(self, key: str) -> bool:
        with self._lock:
            if key in self._values:
                del self._values[key]
                return True
            return False

    @property
    def alpha(self) -> float:
        return self._alpha
