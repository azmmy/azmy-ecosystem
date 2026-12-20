"""Messaging Bus - واجهة حقيقية تستخدم MessageBus من Backbone."""
import os, sys
from pathlib import Path
from typing import Dict, Any, List, Callable

sys.path.insert(0, str(Path.home() / "systems/backbone/src"))

from backbone_agents.multi_agent.bus import MessageBus
from backbone_agents.cluster import TaskMessage, HeartbeatMessage, ResultMessage


class MessagingBus:
    """ناقل الرسائل الحقيقي - يستخدم MessageBus من Backbone."""
    
    def __init__(self, max_bytes: int = 65536):
        self._bus = MessageBus(max_bytes=max_bytes)
        self._sent_count = 0
    
    def register(self, name: str, handler: Callable[[dict], Any]) -> Dict[str, Any]:
        self._bus.register(name, handler)
        return {"success": True, "registered": name}
    
    def unregister(self, name: str) -> Dict[str, Any]:
        self._bus.unregister(name)
        return {"success": True, "unregistered": name}
    
    def send(self, target: str, payload: dict) -> Dict[str, Any]:
        result = self._bus.send(target, payload)
        self._sent_count += 1
        return {"success": True, "target": target, "result": result}
    
    def list_agents(self) -> List[str]:
        return list(self._bus.names())
    
    def get_stats(self) -> Dict[str, Any]:
        return {"backbone_connected": True, "agents": len(self.list_agents()), "sent": self._sent_count}
