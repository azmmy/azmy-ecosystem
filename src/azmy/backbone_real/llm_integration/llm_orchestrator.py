"""المنسق الرئيسي للتكامل مع LLMs (LLM Orchestrator)"""
import logging
from typing import Dict, Any, Optional
from .secure_client import SecureLLMClient
from .prompt_guard import PromptGuard
from .rate_limiter import RateLimiter
from .response_validator import ResponseValidator

logger = logging.getLogger("backbone.llm.orchestrator")

class LLMOrchestrator:
    """ينسق التكامل الآمن مع النماذج اللغوية"""
    
    def __init__(self, api_endpoint: str, api_key: str, max_requests_per_minute: int = 10):
        self.client = SecureLLMClient(api_endpoint, api_key)
        self.guard = PromptGuard()
        self.limiter = RateLimiter(max_requests_per_minute)
        self.validator = ResponseValidator()
        self.logger = logging.getLogger("backbone.llm.orchestrator")
    
    def query(self, agent_id: str, prompt_data: Dict[str, Any]) -> Optional[str]:
        """استعلام آمن من LLM"""
        # 1. التحقق من Rate Limiting
        if not self.limiter.can_send(agent_id):
            self.logger.warning(f"⚠️ الوكيل {agent_id} تجاوز حد الطلبات")
            return None
        
        # 2. التحقق من أمان الـ Prompt
        if not self.guard.validate_prompt(prompt_data):
            self.logger.error(f"⚠️ الوكيل {agent_id} أرسل Prompt غير آمن")
            return None
        
        # 3. تنظيف الـ Prompt
        sanitized_prompt = self.guard.sanitize_prompt(prompt_data)
        
        # 4. بناء الطلب
        request_payload = {
            "model": "gpt-3.5-turbo", # يمكن تخصيصه
            "messages": [
                {"role": "user", "content": str(sanitized_prompt)}
            ],
            "max_tokens": 500,
            "temperature": 0.7
        }
        
        # 5. إرسال الطلب
        self.limiter.record_request(agent_id)
        response = self.client.send_request(request_payload)
        
        # 6. التحقق من الاستجابة
        if not self.validator.validate_response(response):
            self.logger.error(f"⚠️ استجابة غير صالحة من LLM")
            return None
        
        # 7. استخراج النتيجة
        result = self.validator.extract_result(response)
        
        # 8. تسجيل آمن (بدون تسجيل الـ Prompt الكامل)
        self.logger.info(f"✅ الوكيل {agent_id} حصل على استجابة من LLM (طول: {len(result) if result else 0} حرف)")
        
        return result
