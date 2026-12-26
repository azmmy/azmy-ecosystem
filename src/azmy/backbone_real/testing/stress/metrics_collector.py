"""جامع المقاييس الآمن (Secure Metrics Collector) - لا يسرب بيانات الحمولة"""
import logging
from typing import Dict, Any
from dataclasses import dataclass, asdict

@dataclass
class SafeMetrics:
    """مقاييس آمنة بدون بيانات حساسة"""
    total_executions: int = 0
    successful_executions: int = 0
    failed_executions: int = 0
    avg_latency_ms: float = 0.0
    max_latency_ms: float = 0.0
    min_latency_ms: float = 0.0
    backpressure_events: int = 0

class SecureMetricsCollector:
    """جامع مقاييس آمن يمنع تسريب البيانات"""
    
    def __init__(self):
        self.logger = logging.getLogger("backbone.testing.stress.metrics_collector")
        self._metrics = SafeMetrics()
    
    def record_execution(self, success: bool, latency_ms: float, backpressure: bool = False):
        """تسجيل تنفيذ بدون حفظ بيانات الحمولة"""
        self._metrics.total_executions += 1
        
        if success:
            self._metrics.successful_executions += 1
        else:
            self._metrics.failed_executions += 1
        
        # تحديث إحصائيات الزمن
        if self._metrics.total_executions == 1:
            self._metrics.avg_latency_ms = latency_ms
            self._metrics.max_latency_ms = latency_ms
            self._metrics.min_latency_ms = latency_ms
        else:
            # حساب المتوسط المتحرك
            n = self._metrics.total_executions
            self._metrics.avg_latency_ms = (self._metrics.avg_latency_ms * (n - 1) + latency_ms) / n
            self._metrics.max_latency_ms = max(self._metrics.max_latency_ms, latency_ms)
            self._metrics.min_latency_ms = min(self._metrics.min_latency_ms, latency_ms)
        
        if backpressure:
            self._metrics.backpressure_events += 1
    
    def get_safe_report(self) -> Dict[str, Any]:
        """الحصول على تقرير آمن بدون بيانات حساسة"""
        return asdict(self._metrics)
    
    def reset(self):
        """إعادة تعيين المقاييس"""
        self._metrics = SafeMetrics()
