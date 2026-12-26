"""القارئ الآمن للمقاييس (Secure Metrics Reader)
يضمن استخراج المقاييس الإحصائية فقط دون أي محتوى حمولة (Payload).
"""
import logging
from typing import Dict, Any, Callable

logger = logging.getLogger("backbone.interfaces.dashboard.reader")

class SecureMetricsReader:
    def __init__(self, metrics_provider: Callable[[], Dict[str, Any]]):
        """
        metrics_provider: دالة تعيد قاموس المقاييس (يجب أن تكون آمنة مسبقاً)
        """
        self.metrics_provider = metrics_provider
    
    def get_safe_display_metrics(self) -> Dict[str, Any]:
        """يجلب المقاييس وينظفها للتأكد من عدم وجود بيانات حساسة"""
        try:
            raw_metrics = self.metrics_provider()
            safe_metrics = {}
            
            # قائمة بالمفاتيح المسموح بها للعرض (Allowlist)
            allowed_keys = {
                'total_executions', 'successful_executions', 'validation_errors',
                'backpressure_rejections', 'system_errors', 'agent_name', 'status'
            }
            
            for key, value in raw_metrics.items():
                if key in allowed_keys:
                    # ضمان أن القيمة من نوع أساسي (رقم أو نص قصير)
                    if isinstance(value, (int, float, str)):
                        safe_metrics[key] = str(value)[:50] # منع النصوص الطويلة جداً
                    else:
                        safe_metrics[key] = type(value).__name__
                else:
                    logger.debug(f"تم حظر مفتاح غير مسموح للعرض: {key}")
            
            return safe_metrics
        except Exception as e:
            logger.error(f"فشل قراءة المقاييس بأمان: {e}")
            return {"error": "Metrics unavailable"}
