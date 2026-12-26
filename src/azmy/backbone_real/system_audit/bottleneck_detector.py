"""
Bottleneck Detector - كاشف الاختناقات
"""
from typing import Dict, Any, List

class BottleneckDetector:
    def __init__(self, metrics: Dict[str, Dict[str, Any]]):
        self.metrics = metrics
        self.thresholds = {"max_duration_seconds": 0.5, "max_peak_memory_mb": 10.0}

    def detect(self) -> List[Dict[str, Any]]:
        bottlenecks = []
        for task_name, data in self.metrics.items():
            issues = []
            if data["duration_seconds"] > self.thresholds["max_duration_seconds"]:
                issues.append(f"High execution time: {data['duration_seconds']:.3f}s")
            memory_mb = data["peak_memory_bytes"] / (1024 * 1024)
            if memory_mb > self.thresholds["max_peak_memory_mb"]:
                issues.append(f"High memory usage: {memory_mb:.2f} MB")
            if issues:
                bottlenecks.append({"task": task_name, "issues": issues, "metrics": data})
        return bottlenecks
