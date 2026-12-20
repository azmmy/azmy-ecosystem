"""Swarms Manager - واجهة إدارة فرق الوكلاء متعددة التخصصات."""
from __future__ import annotations
import sys
from pathlib import Path
from typing import Dict, Any, List

sys.path.insert(0, str(Path.home() / "systems/backbone/src"))

class SwarmsManager:
    """إدارة فرق الوكلاء (Swarms) - واجهة مُعرّضة من Backbone."""
    
    def __init__(self):
        self._backbone = None
        self._swarms = {}
        self._load()
    
    def _load(self):
        try:
            from backbone_agents.swarms import SwarmManager as BackboneSwarm
            self._backbone = BackboneSwarm()
            print("🐝 [Swarms] تم تحميل واجهة إدارة الفرق")
        except ImportError:
            print("⚠️  [Swarms] Backbone swarms غير متاح - استخدام محاكاة")
    
    def create_swarm(self, name: str, agents: List[str]) -> Dict[str, Any]:
        """إنشاء فريق وكلاء جديد."""
        if self._backbone:
            return self._backbone.create(name, agents)
        return {"success": True, "swarm_name": name, "agents": agents, "status": "created"}
    
    def list_swarms(self) -> Dict[str, Any]:
        """سرد الفرق النشطة."""
        if self._backbone:
            return {"swarms": self._backbone.list()}
        return {"swarms": list(self._swarms.keys())}
    
    def get_stats(self) -> Dict[str, Any]:
        return {"backbone_connected": bool(self._backbone), "active_swarms": len(self._swarms)}
