"""مدقق استجابات LLM (Response Validator)"""
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger("backbone.llm.response_validator")

class ResponseValidator:
    """يتحقق من صحة استجابات LLM"""
    
    def __init__(self):
        self.logger = logging.getLogger("backbone.llm.response_validator")
    
    def validate_response(self, response: Optional[Dict[str, Any]]) -> bool:
        """التحقق من أن الاستجابة صالحة"""
        if response is None:
            return False
        
        # التحقق من وجود الحقول الأساسية
        if 'choices' not in response and 'result' not in response:
            self.logger.warning("⚠️ الاستجابة لا تحتوي على حقل 'choices' أو 'result'")
            return False
        
        return True
    
    def extract_result(self, response: Dict[str, Any]) -> Optional[str]:
        """استخراج النتيجة من الاستجابة"""
        try:
            # OpenAI format
            if 'choices' in response and len(response['choices']) > 0:
                return response['choices'][0].get('message', {}).get('content', '')
            
            # Generic format
            if 'result' in response:
                return str(response['result'])
            
            return None
        except Exception as e:
            self.logger.error(f"فشل استخراج النتيجة: {e}")
            return None
