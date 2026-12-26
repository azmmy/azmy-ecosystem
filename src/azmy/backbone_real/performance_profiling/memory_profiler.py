"""
Memory Profiler - محلل استهلاك الذاكرة
يتتبع ذروة استهلاك الذاكرة باستخدام tracemalloc المدمج.
Zero external dependencies. Thread-safe.
"""
import tracemalloc
import functools
import threading
from typing import Callable, Any, Dict


class MemoryProfiler:
    def __init__(self):
        self._metrics: Dict[str, Dict[str, float]] = {}
        self._lock = threading.Lock()
        self._is_started = False

    def start(self) -> None:
        with self._lock:
            if not self._is_started:
                tracemalloc.start()
                self._is_started = True

    def stop(self) -> None:
        with self._lock:
            if self._is_started:
                tracemalloc.stop()
                self._is_started = False

    def profile(self, func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            with self._lock:
                if not self._is_started:
                    tracemalloc.start()
                    self._is_started = True
            
            try:
                result = func(*args, **kwargs)
            finally:
                with self._lock:
                    current, peak = tracemalloc.get_traced_memory()
                    func_name = func.__name__
                    
                    if func_name not in self._metrics:
                        self._metrics[func_name] = {"calls": 0, "peak_memory_bytes": 0}
                    
                    self._metrics[func_name]["calls"] += 1
                    self._metrics[func_name]["peak_memory_bytes"] = max(
                        self._metrics[func_name]["peak_memory_bytes"], peak
                    )
            return result
        return wrapper

    def get_metrics(self) -> Dict[str, Dict[str, float]]:
        with self._lock:
            return {k: v.copy() for k, v in self._metrics.items()}

    def reset(self) -> None:
        with self._lock:
            self._metrics.clear()
