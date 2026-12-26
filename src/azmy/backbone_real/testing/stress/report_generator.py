"""مولد التقرير النهائي (Report Generator)"""
import json
import logging
from typing import Dict, Any
from datetime import datetime
from .load_generator import StressTestResult
from .metrics_collector import SecureMetricsCollector

class ReportGenerator:
    """يولد تقارير اختبار الإجهاد"""
    
    def __init__(self):
        self.logger = logging.getLogger("backbone.testing.stress.report_generator")
    
    def generate_json_report(self, result: StressTestResult, metrics: SecureMetricsCollector) -> str:
        """توليد تقرير JSON"""
        report = {
            "timestamp": datetime.now().isoformat(),
            "test_result": {
                "total_requests": result.total_requests,
                "successful_requests": result.successful_requests,
                "failed_requests": result.failed_requests,
                "avg_response_time_ms": round(result.avg_response_time_ms, 2),
                "p95_response_time_ms": round(result.p95_response_time_ms, 2),
                "p99_response_time_ms": round(result.p99_response_time_ms, 2),
                "requests_per_second": round(result.requests_per_second, 2),
                "error_rate_percent": round(result.error_rate_percent, 2)
            },
            "safe_metrics": metrics.get_safe_report()
        }
        return json.dumps(report, indent=2, ensure_ascii=False)
    
    def generate_summary(self, result: StressTestResult) -> str:
        """توليد ملخص نصي"""
        lines = [
            "=" * 60,
            "ملخص اختبار الإجهاد",
            "=" * 60,
            f"إجمالي الطلبات: {result.total_requests}",
            f"الناجح: {result.successful_requests}",
            f"الفاشل: {result.failed_requests}",
            f"معدل النجاح: {100 - result.error_rate_percent:.2f}%",
            f"الطلبات/ثانية: {result.requests_per_second:.2f}",
            f"متوسط زمن الاستجابة: {result.avg_response_time_ms:.2f}ms",
            f"P95 زمن الاستجابة: {result.p95_response_time_ms:.2f}ms",
            f"P99 زمن الاستجابة: {result.p99_response_time_ms:.2f}ms",
            "=" * 60
        ]
        return "\n".join(lines)
