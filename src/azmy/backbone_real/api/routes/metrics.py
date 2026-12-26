"""مسارات المقاسات والتتبع."""
from __future__ import annotations
import json
from http.server import BaseHTTPRequestHandler
from ...observability.metrics import get_metrics_collector
from ...observability.tracing import get_flow_tracer


def register_metrics_routes(handler_class):
    """تسجيل مسارات المقاسات في المعالج."""
    
    original_do_get = handler_class.do_GET
    
    def do_get_with_metrics(self):
        if self.path == "/api/v1/metrics/system":
            self._send_json(get_metrics_collector().get_system_summary())
        elif self.path == "/api/v1/metrics/agents":
            self._send_json(get_metrics_collector().get_all_metrics())
        elif self.path.startswith("/api/v1/metrics/agent/"):
            agent_id = self.path.split("/")[-1]
            m = get_metrics_collector().get_agent_metrics(agent_id)
            self._send_json(m.to_dict() if m else {"error": "not_found"}, 200 if m else 404)
        elif self.path == "/api/v1/traces":
            limit = int(self.path.split("=")[-1]) if "limit=" in self.path else 50
            self._send_json(get_flow_tracer().get_all_traces(limit=limit))
        elif self.path.startswith("/api/v1/trace/"):
            task_id = self.path.split("/")[-1]
            t = get_flow_tracer().get_trace(task_id)
            self._send_json(t.to_dict() if t else {"error": "not_found"}, 200 if t else 404)
        else:
            original_do_get(self)
    
    handler_class.do_GET = do_get_with_metrics
