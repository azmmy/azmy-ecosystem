"""
Function Profiler - محلل أداء الدوال
يقيس زمن تنفيذ الدوال بدقة باستخدام Decorators.
Zero external dependencies. Thread-safe.
"""
import time
import functools
import threading
from typing import Callable, Any, Dict


class FunctionProfiler:
    def __init__(self):
        self._metrics: Dict[str, Dict[str, float]] = {}
        self._lock = threading.Lock()

    def profile(self, func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.perf_counter()
            status = "success"
            try:
                result = func(*args, **kwargs)
            except Exception as e:
                status = f"error: {str(e)}"
                raise
            finally:
                end_time = time.perf_counter()
                duration = end_time - start_time
                func_name = func.__name__
                
                with self._lock:
                    if func_name not in self._metrics:
                        self._metrics[func_name] = {
                            "calls": 0, "total_time": 0.0, 
                            "max_time": 0.0, "errors": 0
                        }
                    
                    self._metrics[func_name]["calls"] += 1
                    self._metrics[func_name]["total_time"] += duration
                    self._metrics[func_name]["max_time"] = max(
                        self._metrics[func_name]["max_time"], duration
                    )
                    if status != "success":
                        self._metrics[func_name]["errors"] += 1
                        
            return result
        return wrapper

    def get_metrics(self) -> Dict[str, Dict[str, float]]:
        with self._lock:
            return {k: v.copy() for k, v in self._metrics.items()}

    def reset(self) -> None:
        with self._lock:
            self._metrics.clear()
