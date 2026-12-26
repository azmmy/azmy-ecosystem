"""عميل HTTP آمن للتكامل مع LLMs (Secure LLM Client) - urllib فقط"""
import urllib.request
import urllib.error
import json
import logging
import ssl
from typing import Dict, Any, Optional

logger = logging.getLogger("backbone.llm.secure_client")

class SecureLLMClient:
    """عميل آمن للتواصل مع APIs النماذج اللغوية"""
    
    def __init__(self, api_endpoint: str, api_key: str, timeout: int = 30):
        self.api_endpoint = api_endpoint
        self.api_key = api_key
        self.timeout = timeout
        self.logger = logging.getLogger("backbone.llm.secure_client")
        
        # TLS إلزامي
        self._ssl_context = ssl.create_default_context()
        self._ssl_context.verify_mode = ssl.CERT_REQUIRED
        self._ssl_context.check_hostname = True
    
    def send_request(self, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """إرسال طلب آمن إلى API"""
        try:
            data = json.dumps(payload).encode('utf-8')
            req = urllib.request.Request(
                self.api_endpoint,
                data=data,
                headers={
                    'Content-Type': 'application/json',
                    'x-goog-api-key': self.api_key,
                    'User-Agent': 'BackboneAgents/1.0'
                },
                method='POST'
            )
            
            with urllib.request.urlopen(req, timeout=self.timeout, context=self._ssl_context) as response:
                response_data = response.read().decode('utf-8')
                return json.loads(response_data)
        
        except urllib.error.HTTPError as e:
            self.logger.error(f"خطأ HTTP: {e.code} - {e.reason}")
            return None
        except urllib.error.URLError as e:
            self.logger.error(f"خطأ في الاتصال: {e.reason}")
            return None
        except Exception as e:
            self.logger.error(f"خطأ غير متوقع: {e}")
            return None
