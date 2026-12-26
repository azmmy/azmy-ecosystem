"""
Memory Pool Management
إدارة بركة الذاكرة: إعادة استخدام الكائنات لتقليل عبء جمع البيانات المهملة (GC).
Zero external dependencies. Strictly lazy-loaded.
"""
import queue
import threading
from typing import TypeVar, Callable, Any

T = TypeVar('T')

class ObjectPool:
    def __init__(self, factory: Callable[[], T], max_size: int = 100):
        self._factory = factory
        self._max_size = max_size
        self._pool: queue.Queue = queue.Queue(maxsize=max_size)
        self._lock = threading.Lock()
        self._created_count = 0

    def acquire(self) -> T:
        try:
            return self._pool.get_nowait()
        except queue.Empty:
            with self._lock:
                self._created_count += 1
            return self._factory()

    def release(self, obj: T) -> None:
        try:
            self._pool.put_nowait(obj)
        except queue.Full:
            pass  # Pool is full, let GC handle the object

    @property
    def stats(self) -> dict:
        return {
            "current_size": self._pool.qsize(),
            "max_size": self._max_size,
            "total_created": self._created_count
        }
