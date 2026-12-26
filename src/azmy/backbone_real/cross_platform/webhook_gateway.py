"""
Webhook Gateway - بوابة Webhooks المعزولة
ترسل إشعارات خارجية مع توقيع أمني (HMAC) وتحميل كسول صارم.
Zero external dependencies in core (urllib loaded lazily).
"""
import json
import hmac
import hashlib
from typing import Dict, Any

class WebhookGateway:
    def __init__(self, secret_key: str, timeout: float = 5.0):
        self._secret_key = secret_key.encode('utf-8')
        self._timeout = timeout
        self._urllib = None

    def _get_urllib(self):
        if self._urllib is None:
            import urllib.request
            import urllib.error
            self._urllib = (urllib.request, urllib.error)
        return self._urllib

    def _generate_signature(self, payload_str: str) -> str:
        return hmac.new(self._secret_key, payload_str.encode('utf-8'), hashlib.sha256).hexdigest()

    def send(self, url: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        urllib_req, urllib_err = self._get_urllib()
        json_payload = json.dumps(payload)
        signature = self._generate_signature(json_payload)
        
        req = urllib_req.Request(
            url, 
            data=json_payload.encode('utf-8'),
            headers={
                'Content-Type': 'application/json',
                'X-Webhook-Signature': f"sha256={signature}"
            },
            method="POST"
        )
        
        try:
            with urllib_req.urlopen(req, timeout=self._timeout) as response:
                return {"status": response.status, "success": True}
        except urllib_err.HTTPError as e:
            return {"status": e.code, "success": False, "error": str(e)}
        except urllib_err.URLError as e:
            return {"status": 0, "success": False, "error": str(e.reason)}
