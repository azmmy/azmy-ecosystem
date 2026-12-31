"""مراقب آمن لوكلاء سير العمل (Secure Workflow Agent Monitor)"""
import logging
from dataclasses import dataclass
from typing import Dict, Any

@dataclass
class AgentMetrics:
    total_executions: int = 0
    successful_executions: int = 0
    validation_errors: int = 0
    backpressure_rejections: int = 0
    system_errors: int = 0

class WorkflowAgentMonitor:
    """مراقب يجمع المقاييس الأمنية والأدائية دون تسريب البيانات الحساسة"""

    def __init__(self, agent_name: str):
        self.agent_name = agent_name
        self.metrics = AgentMetrics()
        self.logger = logging.getLogger(f"backbone.monitor.{agent_name}")

    def record_execution(self, status: str, payload_sample: Dict[str, Any] = None):
        self.metrics.total_executions += 1

        if status == "success":
            self.metrics.successful_executions += 1
        elif status == "validation_error":
            self.metrics.validation_errors += 1
            self.logger.warning(f"تم رفض مهمة بسبب خطأ تحقق: {self.agent_name}")
        elif status == "rejected":
            self.metrics.backpressure_rejections += 1
            self.logger.warning(f"تم رفض المهمة بسبب ضغط النظام (Backpressure): {self.agent_name}")
        else:
            self.metrics.system_errors += 1
            self.logger.error(f"فشل تنفيذ المهمة: {self.agent_name}")

        # تسجيل عينة آمنة من الحمولة (فقط أنواع البيانات، بدون القيم الفعلية لضمان السرية)
        if payload_sample:
            safe_sample = {k: type(v).__name__ for k, v in payload_sample.items()}
            self.logger.debug(f"نوع بيانات المدخلات: {safe_sample}")

    def get_secure_report(self) -> str:
        """يولد تقريراً آمناً خالياً من أي بيانات حساسة"""
        success_rate = (
            self.metrics.successful_executions / self.metrics.total_executions * 100
            if self.metrics.total_executions > 0
            else 0.0
        )

        report = [
            f"📊 تقرير المراقبة الآمن للوكيل: {self.agent_name}",
            "=" * 50,
            f"إجمالي التنفيذ: {self.metrics.total_executions}",
            f"نسبة النجاح: {success_rate:.1f}%",
            f"أخطاء التحقق: {self.metrics.validation_errors}",
            f"رفض بسبب الضغط (Backpressure): {self.metrics.backpressure_rejections}",
            f"أخطاء النظام: {self.metrics.system_errors}",
            "=" * 50,
            "✅ ملاحظة: هذا التقرير لا يحتوي على أي بيانات حمولة (Payload) فعلية لضمان السرية."
        ]
        return "\n".join(report)
