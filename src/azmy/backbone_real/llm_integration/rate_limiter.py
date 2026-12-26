"""محدد معدل الاستخدام (Rate Limiter)"""
import time
import logging
from typing import Dict
from collections import defaultdict

logger = logging.getLogger("backbone.llm.rate_limiter")

class RateLimiter:
    """يحد من عدد الطلبات لكل وكيل"""
    
    def __init__(self, max_requests_per_minute: int = 10):
        self.max_requests = max_requests_per_minute
        self.requests: Dict[str, list] = defaultdict(list)
        self.logger = logging.getLogger("backbone.llm.rate_limiter")
    
    def can_send(self, agent_id: str) -> bool:
        """التحقق من أن الوكيل يمكنه إرسال طلب"""
        current_time = time.time()
        
        # إزالة الطلبات القديمة (أكثر من دقيقة)
        self.requests[agent_id] = [
            t for t in self.requests[agent_id]
            if current_time - t < 60
        ]
        
        # التحقق من الحد
        if len(self.requests[agent_id]) >= self.max_requests:
            self.logger.warning(f"⚠️ الوكيل {agent_id} تجاوز حد الطلبات ({self.max_requests}/دقيقة)")
            return False
        
        return True
    
    def record_request(self, agent_id: str):
        """تسجيل طلب جديد"""
        self.requests[agent_id].append(time.time())
