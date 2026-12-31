"""
HTTP Gateway - بوابة HTTP معزولة
تستخدم urllib المدمج مع تحميل كسول صارم (Strict Lazy Loading).
"""
import json
from typing import Any, Dict, Optional
from .base_gateway import BaseGateway

class HTTPGateway(BaseGateway):
    def __init__(self, base_url: str, timeout: float = 5.0):
        self.base_url = base_url
        self.timeout = timeout
        self._urllib = None  # Lazy loading placeholder

    def _get_urllib(self):
        if self._urllib is None:
            import urllib.request
            import urllib.error
            self._urllib = (urllib.request, urllib.error)
        return self._urllib

    def connect(self) -> bool:
        # Trigger lazy loading upon connection attempt
        self._get_urllib()
        return True

    def disconnect(self) -> bool:
        self._urllib = None
        return True

    def execute(
        self,
        method: str = "GET",
        path: str = "",
        data: Optional[Dict] = None,
        headers: Optional[Dict] = None,
    ) -> Dict[str, Any]:
        urllib_req, urllib_err = self._get_urllib()
        url = f"{self.base_url.rstrip('/')}/{path.lstrip('/')}"

        req_data = None
        req_headers = headers or {}

        if method.upper() in ["POST", "PUT", "PATCH"] and data:
            req_data = json.dumps(data).encode('utf-8')
            req_headers['Content-Type'] = 'application/json'

        req = urllib_req.Request(url, data=req_data, headers=req_headers, method=method.upper())

        try:
            with urllib_req.urlopen(req, timeout=self.timeout) as response:
                body = response.read().decode('utf-8')
                return {
                    "status": response.status,
                    "headers": dict(response.headers),
                    "body": json.loads(body) if body else None
                }
        except urllib_err.HTTPError as e:
            return {"status": e.code, "error": str(e), "body": e.read().decode('utf-8') if e.fp else ""}
        except urllib_err.URLError as e:
            return {"status": 0, "error": str(e.reason)}
