"""
Agent Registry - سجل الوكلاء المولدين
يسجل الوكلاء المولدين ويديرهم.
Zero external dependencies.
"""
import hashlib
from typing import Dict, Any
from datetime import datetime


class AutonomousAgentRegistry:
    """سجل الوكلاء المولدين ذاتياً"""

    def __init__(self):
        self._agents: Dict[str, Dict[str, Any]] = {}

    def register(self, agent_name: str, agent_code: str, metadata: Dict[str, Any] = None) -> str:
        """تسجيل وكيل جديد"""
        if agent_name in self._agents:
            raise ValueError(f"Agent '{agent_name}' already registered")
        
        agent_id = hashlib.sha256(f"{agent_name}:{datetime.now().isoformat()}".encode()).hexdigest()[:16]
        
        self._agents[agent_name] = {
            "agent_id": agent_id,
            "name": agent_name,
            "code": agent_code,
            "metadata": metadata or {},
            "registered_at": datetime.now().isoformat()
        }
        
        return agent_id

    def get_agent(self, agent_name: str) -> Dict[str, Any]:
        """الحصول على وكيل مسجل"""
        if agent_name not in self._agents:
            raise ValueError(f"Agent '{agent_name}' not found")
        return self._agents[agent_name]

    def list_agents(self) -> list:
        """قائمة بأسماء الوكلاء المسجلين"""
        return list(self._agents.keys())

    def unregister(self, agent_name: str) -> bool:
        """إلغاء تسجيل وكيل"""
        if agent_name in self._agents:
            del self._agents[agent_name]
            return True
        return False
