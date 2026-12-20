"""Swarms Manager - واجهة حقيقية تستخدم SecureNegotiationBus من Backbone."""
import os, sys
from pathlib import Path
from typing import Dict, Any, List

sys.path.insert(0, str(Path.home() / "systems/backbone/src"))

from backbone_agents.negotiation import SecureNegotiationBus
from backbone_agents.distributed import SecureChannel


class SwarmsManager:
    """إدارة الفرق الحقيقية - تستخدم SecureNegotiationBus من Backbone."""
    
    def __init__(self):
        self._swarms = {}
        self._channels = {}
    
    def create_swarm(self, name: str, agents: List[str]) -> Dict[str, Any]:
        bus_secret = os.urandom(32)
        bus = SecureNegotiationBus(bus_id=name, bus_secret=bus_secret)
        shared_secret = os.urandom(32)
        channel = SecureChannel(shared_secret=shared_secret)
        for agent in agents:
            bus.register_agent(agent)
        self._swarms[name] = {"bus": bus, "agents": agents}
        self._channels[name] = channel
        return {"success": True, "swarm_name": name, "agents": agents}
    
    def list_swarms(self) -> List[str]:
        return list(self._swarms.keys())
    
    def get_agents(self, swarm_name: str) -> List[str]:
        return self._swarms.get(swarm_name, {}).get("agents", [])
    
    def get_stats(self) -> Dict[str, Any]:
        return {"backbone_connected": True, "swarms": len(self._swarms)}
