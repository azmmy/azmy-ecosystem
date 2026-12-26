"""مدقق أمان الوثائق (Documentation Security Auditor)"""
import re
import logging
from typing import List, Dict, Any

logger = logging.getLogger("backbone.docs.security_auditor")

class DocsSecurityAuditor:
    """يفحص الوثائق المولدة للتأكد من عدم تسريب الأسرار"""
    
    SECRET_PATTERNS = [
        re.compile(r'(?i)(api_key|secret|token|password)\s*[:=]\s*["\'][^"\']{8,}["\']'),
        re.compile(r'AKIA[0-9A-Z]{16}'), # AWS Access Key
        re.compile(r'-----BEGIN (RSA |EC |OPENSSH |)PRIVATE KEY-----'),
    ]
    
    def __init__(self):
        self.logger = logging.getLogger("backbone.docs.security_auditor")
    
    def audit_content(self, content: str, file_name: str) -> bool:
        """فحص محتوى الوثيقة بحثاً عن أنماط خطيرة"""
        for pattern in self.SECRET_PATTERNS:
            if pattern.search(content):
                self.logger.error(f"⚠️ تسريب أمني محتمل في {file_name}: نمط {pattern.pattern} تم اكتشافه!")
                return False
        return True
    
    def audit_extracted_data(self, data: List[Dict[str, Any]]) -> bool:
        """فحص البيانات المستخرجة قبل التحويل إلى Markdown"""
        import json
        json_str = json.dumps(data)
        return self.audit_content(json_str, "extracted_data")
