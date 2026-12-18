"""HealthMonitorAgent Adapter — ربط حقيقي مع Backbone."""
from typing import Dict, Any


class HealthMonitorAdapter:
    """محول لـ HealthMonitorAgent من Backbone مع Lazy Loading."""
    
    def __init__(self):
        self._agent = None
        self._loaded = False
    
    def _lazy_load(self):
        if self._loaded:
            return
        try:
            from azmy.backbone_real.agents.monitoring.health_monitor_agent import HealthMonitorAgent
            self._agent = HealthMonitorAgent()
        except Exception:
            self._agent = None
        self._loaded = True
    
    def check_system(self) -> Dict[str, Any]:
        self._lazy_load()
        if self._agent:
            return self._agent.check_system()
        return {"healthy": False, "fallback": True}
