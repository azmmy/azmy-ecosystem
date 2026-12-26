"""
Rate Limited Sender - المرسل محدود المعدل
يضمن عدم تجاوز حدود معدل الاستدعاء المسموح به للواجهات الخارجية.
Zero external dependencies. Thread-safe.
"""
import time
import threading
from typing import Callable, Any

class RateLimitedSender:
    def __init__(self, max_calls: int, period_seconds: float):
        self.max_calls = max_calls
        self.period_seconds = period_seconds
        self._calls = []
        self._lock = threading.Lock()

    def send(self, func: Callable, *args, **kwargs) -> Any:
        with self._lock:
            now = time.time()
            # إزالة الاستدعاءات الأقدم من الفترة المحددة
            self._calls = [t for t in self._calls if now - t < self.period_seconds]
            
            if len(self._calls) >= self.max_calls:
                wait_time = self.period_seconds - (now - self._calls[0])
                raise RuntimeError(f"Rate limit exceeded. Wait {wait_time:.2f} seconds.")
            
            self._calls.append(now)
            
        return func(*args, **kwargs)
