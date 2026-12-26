"""
Cross-Module Profiler - محلل الأداء عبر الوحدات
"""
import time
import tracemalloc
from typing import Dict, Any, Callable
from .workload_generator import WorkloadGenerator

class CrossModuleProfiler:
    def __init__(self):
        self.workload = WorkloadGenerator()
        self.metrics: Dict[str, Dict[str, Any]] = {}

    def profile_task(self, task_name: str, task_func: Callable, *args, **kwargs) -> Dict[str, Any]:
        if not tracemalloc.is_tracing():
            tracemalloc.start()
        start_time = time.perf_counter()
        try:
            result = task_func(*args, **kwargs)
        finally:
            end_time = time.perf_counter()
            current, peak = tracemalloc.get_traced_memory()
            self.metrics[task_name] = {
                "duration_seconds": round(end_time - start_time, 4),
                "peak_memory_bytes": peak,
                "result_type": str(type(result).__name__)
            }
        return self.metrics[task_name]

    def run_comprehensive_audit(self) -> Dict[str, Dict[str, Any]]:
        self.metrics.clear()
        self.profile_task("cpu_bound_heavy", self.workload.generate_cpu_bound_task, 100000)
        self.profile_task("memory_bound_heavy", self.workload.generate_memory_bound_task, 500000)
        self.profile_task("mixed_workload_short", self.workload.generate_mixed_workload, 0.5)
        return self.metrics
