"""حارس وقت التشغيل (Runtime Guard)
يمنع استيراد وحدات التطوير والتدقيق الثقيلة في وضع الإنتاج لتقليل استهلاك الذاكرة ووقت البدء.
"""
import os
import logging

logger = logging.getLogger("backbone.core.runtime_guard")

# تحديد وضع التشغيل (الافتراضي هو الإنتاج للأمان الأقصى)
RUNTIME_MODE = os.environ.get("BACKBONE_MODE", "prod").lower()

def require_dev_mode(module_name: str):
    """يتحقق من وضع التطوير قبل السماح باستيراد وحدة معينة"""
    if RUNTIME_MODE != "dev":
        logger.warning(f"تم منع استيراد '{module_name}' في وضع الإنتاج (BACKBONE_MODE={RUNTIME_MODE}).")
        raise ImportError(f"Unit '{module_name}' is restricted to development mode. Set BACKBONE_MODE=dev to enable.")

def is_dev_mode() -> bool:
    """إرجاع حالة وضع التشغيل الحالي"""
    return RUNTIME_MODE == "dev"
