"""مسارات إدارة الوكلاء."""
from __future__ import annotations


def register_agent_routes(handler_class):
    """تسجيل مسارات الوكلاء (placeholder للتكامل المستقبلي)."""
    
    original_do_get = handler_class.do_GET
    
    def do_get_with_agents(self):
        if self.path == "/api/v1/agents":
            # placeholder: سيُربط بـ PatternRegistry لاحقاً
            self._send_json({"agents": [], "status": "ready"})
        elif self.path.startswith("/api/v1/agent/"):
            agent_id = self.path.split("/")[-1]
            self._send_json({"agent_id": agent_id, "status": "placeholder"})
        else:
            original_do_get(self)
    
    handler_class.do_GET = do_get_with_agents
