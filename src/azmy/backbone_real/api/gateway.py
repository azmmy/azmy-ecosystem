"""بوابة API موحدة وآمنة (Unified API Gateway).

يدعم GET (قراءة metrics/traces) و POST (تنفيذ إضافات عبر registry مشترك).
الـ registry يُحقن من serve في نفس الذاكرة — لا عملية منفصلة.
"""
from __future__ import annotations
import json
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from typing import Optional, Any

from .auth import get_token_store, get_rate_limiter
from .routes.metrics import register_metrics_routes
from .routes.agents import register_agent_routes


class GatewayHandler(BaseHTTPRequestHandler):
    """معالج طلبات API Gateway. _registry يُحقن خارجياً."""

    _registry = None  # class-level، يُضبط من serve

    def log_message(self, format, *args):
        pass

    def _send_json(self, data: Any, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False, default=str).encode("utf-8"))

    def _authenticate(self) -> Optional[dict]:
        auth_header = self.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return None
        return get_token_store().validate(auth_header[7:])

    def _check_rate_limit(self, token: str) -> tuple:
        return get_rate_limiter().allow(token)

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
        self.end_headers()

    def do_POST(self) -> None:
        # تنفيذ إضافة عبر registry المشترك (نفس ذاكرة serve)
        if self.path == "/api/v1/execute":
            token_info = self._authenticate()
            if not token_info:
                self._send_json({"error": "unauthorized"}, 401)
                return
            token = self.headers.get("Authorization", "").split(" ")[1]
            allowed, info = self._check_rate_limit(token)
            if not allowed:
                self._send_json({"error": "rate_limited", "retry_after": info["retry_after"]}, 429)
                return
            if self._registry is None:
                self._send_json({"error": "registry_not_connected"}, 503)
                return
            try:
                length = int(self.headers.get("Content-Length", 0))
                body = json.loads(self.rfile.read(length)) if length else {}
                kernel_id = body.get("kernel_id", "kernel.runtime")
                addon_id = body.get("addon_id")
                payload = body.get("payload", {})
                if not addon_id:
                    self._send_json({"error": "missing addon_id"}, 400)
                    return
                result, ctx = self._registry.execute(kernel_id, addon_id, payload)
                self._send_json({
                    "status": "ok",
                    "result": result,
                    "events": ctx.emitted_events,
                })
            except Exception as e:
                self._send_json({"status": "error", "error": str(e)}, 400)
            return
        # تسجيل إضافة ديناميكياً
        if self.path == "/api/v1/register":
            token_info = self._authenticate()
            if not token_info:
                self._send_json({"error": "unauthorized"}, 401)
                return
            if self._registry is None:
                self._send_json({"error": "registry_not_connected"}, 503)
                return
            try:
                length = int(self.headers.get("Content-Length", 0))
                body = json.loads(self.rfile.read(length)) if length else {}
                from backbone_agents.plugins import AddonManifest, KernelCapability
                caps = frozenset(
                    KernelCapability[c.upper()] if c.upper() in KernelCapability.__members__
                    else KernelCapability.READ_CONTEXT
                    for c in body.get("capabilities", ["read_context"])
                )
                manifest = AddonManifest(
                    addon_id=body["addon_id"],
                    kernel_id=body.get("kernel_id", "kernel.runtime"),
                    requested_capabilities=caps,
                )
                # handler: يستدعي دالة callable من specialists عبر الاستيراد الديناميكي
                module_path = body.get("module")
                class_name = body.get("class_name")
                method = body.get("method", "process")
                if module_path and class_name:
                    import importlib
                    mod = importlib.import_module(module_path)
                    cls = getattr(mod, class_name)
                    instance = cls()
                    def handler(ctx, payload, _inst=instance, _m=method):
                        ctx.require(KernelCapability.READ_CONTEXT)
                        return getattr(_inst, _m)(payload.get("input", {}), payload.get("task", "analyze"))
                else:
                    def handler(ctx, payload):
                        ctx.require(KernelCapability.READ_CONTEXT)
                        return {"echo": payload}
                self._registry.register(manifest, handler)
                self._send_json({"status": "registered", "addon_id": body["addon_id"]})
            except Exception as e:
                self._send_json({"status": "error", "error": str(e)}, 400)
            return
        self._send_json({"error": "not_found"}, 404)

    def do_GET(self) -> None:
        if self.path == "/health":
            self._send_json({"status": "ok", "version": "1.0.0"})
            return
        token_info = self._authenticate()
        if not token_info:
            self._send_json({"error": "unauthorized", "message": "Invalid or missing Bearer token"}, 401)
            return
        token = self.headers.get("Authorization", "").split(" ")[1]
        allowed, info = self._check_rate_limit(token)
        if not allowed:
            self._send_json({"error": "rate_limited", "retry_after": info["retry_after"]}, 429)
            return
        try:
            self._route_get()
        except Exception as e:
            self._send_json({"error": "internal", "message": str(e)}, 500)

    def _route_get(self) -> None:
        if self.path == "/api/v1/info":
            self._send_json({
                "name": "Backbone Agents API",
                "version": "1.0.0",
                "endpoints": [
                    "/api/v1/metrics/system", "/api/v1/metrics/agents",
                    "/api/v1/metrics/agent/{id}", "/api/v1/traces",
                    "/api/v1/trace/{id}", "/api/v1/agents",
                    "POST /api/v1/execute", "POST /api/v1/register",
                ]
            })
        else:
            self._send_json({"error": "not_found"}, 404)


def register_all_routes():
    register_metrics_routes(GatewayHandler)
    register_agent_routes(GatewayHandler)


class APIGateway:
    def __init__(self, host: str = "127.0.0.1", port: int = 8000, registry=None):
        self.host = host
        self.port = port
        self._server: Optional[HTTPServer] = None
        self._thread: Optional[threading.Thread] = None
        register_all_routes()
        if registry is not None:
            GatewayHandler._registry = registry

    def start(self, blocking: bool = False) -> None:
        self._server = HTTPServer((self.host, self.port), GatewayHandler)
        if blocking:
            self._server.serve_forever()
        else:
            self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
            self._thread.start()

    def stop(self) -> None:
        if self._server:
            self._server.shutdown()
            self._server = None

    @property
    def url(self) -> str:
        return f"http://{self.host}:{self.port}"

    @property
    def token_store(self):
        return get_token_store()
