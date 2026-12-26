"""حارس الـ Prompts (Prompt Guard) - Allowlisting صارم"""
import re
import logging
from typing import Dict, Any, List

logger = logging.getLogger("backbone.llm.prompt_guard")

class PromptGuard:
    """يفحص الـ Prompts قبل إرسالها لمنع تسريب البيانات الحساسة"""
    
    SECRET_PATTERNS = [
        re.compile(r'(?i)(api_key|secret|token|password)\s*[:=]\s*["\'][^"\']{8,}["\']'),
        re.compile(r'AKIA[0-9A-Z]{16}'), # AWS Access Key
        re.compile(r'-----BEGIN (RSA |EC |OPENSSH |)PRIVATE KEY-----'),
        re.compile(r'\b\d{3}-\d{2}-\d{4}\b'), # SSN pattern
        re.compile(r'\b\d{16}\b'), # Credit card pattern
    ]
    
    ALLOWED_DATA_TYPES = {
        'text_summary', 'metadata', 'status', 'error_message', 'task_description'
    }
    
    def __init__(self):
        self.logger = logging.getLogger("backbone.llm.prompt_guard")
    
    def validate_prompt(self, prompt_data: Dict[str, Any]) -> bool:
        """التحقق من أن الـ Prompt آمن للإرسال"""
        # 1. فحص الأنماط الخطرة
        prompt_str = str(prompt_data)
        for pattern in self.SECRET_PATTERNS:
            if pattern.search(prompt_str):
                self.logger.error(f"⚠️ تم رفض Prompt يحتوي على نمط خطير: {pattern.pattern}")
                return False
        
        # 2. التحقق من أنواع البيانات المسموحة
        for key in prompt_data.keys():
            if key not in self.ALLOWED_DATA_TYPES and not key.startswith('context_'):
                self.logger.warning(f"⚠️ مفتاح غير مسموح في Prompt: {key}")
                return False
        
        return True
    
    def sanitize_prompt(self, prompt_data: Dict[str, Any]) -> Dict[str, Any]:
        """تنظيف الـ Prompt وإزالة أي بيانات حساسة محتملة"""
        sanitized = {}
        for key, value in prompt_data.items():
            if key in self.ALLOWED_DATA_TYPES or key.startswith('context_'):
                # تقصير النصوص الطويلة جداً
                if isinstance(value, str) and len(value) > 1000:
                    sanitized[key] = value[:1000] + "...[truncated]"
                else:
                    sanitized[key] = value
        return sanitized
