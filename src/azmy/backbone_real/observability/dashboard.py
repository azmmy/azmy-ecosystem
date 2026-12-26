"""لوحة تحكم تفاعلية لمراقبة النظام (الخلفية)."""
from __future__ import annotations
import json
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from typing import Optional, Any
from .metrics import get_metrics_collector
from .tracing import get_flow_tracer


class DashboardHandler(BaseHTTPRequestHandler):
    """معالج HTTP للوحة التحكم."""
    
    def log_message(self, format, *args):
        pass
    
    def _send_json(self, data: Any, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False, default=str).encode("utf-8"))
    
    def do_GET(self) -> None:
        if self.path == "/health":
            self._send_json({"status": "ok"})
        
        elif self.path == "/api/metrics":
            self._send_json({
                "system": get_metrics_collector().get_system_summary(),
                "agents": get_metrics_collector().get_all_metrics()
            })
        
        elif self.path == "/api/traces":
            self._send_json({
                "traces": get_flow_tracer().get_all_traces(limit=50)
            })
        
        elif self.path.startswith("/api/trace/"):
            trace_id = self.path.split("/")[-1]
            trace = get_flow_tracer().get_trace(trace_id)
            if trace:
                self._send_json(trace.to_dict())
            else:
                self._send_json({"error": "not_found"}, 404)
        
        elif self.path == "/":
            # استخدام dashboard.html من web_ui/
            web_ui_dir = Path(__file__).parent.parent / "web_ui"
            dashboard_file = web_ui_dir / "dashboard.html"
            
            if dashboard_file.exists():
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(dashboard_file.read_bytes())
            else:
                self._send_json({"error": "dashboard.html not found"}, 500)
        
        else:
            self._send_json({"error": "not_found"}, 404)


class DashboardServer:
    """خادم لوحة التحكم."""
    
    def __init__(self, host: str = "127.0.0.1", port: int = 8080):
        self.host = host
        self.port = port
        self._server: Optional[HTTPServer] = None
        self._thread: Optional[threading.Thread] = None
    
    def start(self, blocking: bool = False) -> None:
        self._server = HTTPServer((self.host, self.port), DashboardHandler)
        if blocking:
            self._server.serve_forever()
        else:
            self._thread = threading.Thread(
                target=self._server.serve_forever,
                daemon=True
            )
            self._thread.start()
    
    def stop(self) -> None:
        if self._server:
            self._server.shutdown()
            self._server = None
    
    @property
    def url(self) -> str:
        return f"http://{self.host}:{self.port}"
