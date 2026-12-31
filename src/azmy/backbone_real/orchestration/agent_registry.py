"""
Agent Registry & Discovery
سجل وكشف الوكلاء: إدارة حالة الوكلاء وإمكانياتها لاكتشاف الأنسب للمهام.
Zero external dependencies. Strictly lazy-loaded.
"""
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime

@dataclass
class AgentProfile:
    agent_id: str
    capabilities: List[str]
    status: str = "idle"  # idle, busy, offline
    current_load: float = 0.0  # 0.0 to 1.0
    last_seen: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "agent_id": self.agent_id, "capabilities": self.capabilities,
            "status": self.status, "current_load": self.current_load,
            "last_seen": self.last_seen.isoformat(), "metadata": self.metadata
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AgentProfile':
        return cls(
            agent_id=data["agent_id"], capabilities=data["capabilities"],
            status=data["status"], current_load=data["current_load"],
            last_seen=datetime.fromisoformat(data["last_seen"]),
            metadata=data.get("metadata", {})
        )

class AgentRegistry:
    def __init__(self):
        self._agents: Dict[str, AgentProfile] = {}

    def register(
        self,
        agent_id: str,
        capabilities: List[str],
        metadata: Optional[Dict[str, Any]] = None,
    ) -> AgentProfile:
        if agent_id in self._agents:
            raise ValueError(f"Agent {agent_id} already registered")
        profile = AgentProfile(agent_id=agent_id, capabilities=capabilities, metadata=metadata or {})
        self._agents[agent_id] = profile
        return profile

    def unregister(self, agent_id: str) -> bool:
        if agent_id in self._agents:
            del self._agents[agent_id]
            return True
        return False

    def update_status(self, agent_id: str, status: str, load: Optional[float] = None) -> None:
        if agent_id not in self._agents:
            raise ValueError(f"Agent {agent_id} not found")
        self._agents[agent_id].status = status
        self._agents[agent_id].last_seen = datetime.now()
        if load is not None:
            self._agents[agent_id].current_load = max(0.0, min(1.0, load))

    def find_by_capability(self, required_capability: str) -> List[AgentProfile]:
        return [
            agent
            for agent in self._agents.values()
            if agent.status == "idle" and required_capability in agent.capabilities
        ]

    def get_best_agent(self, required_capabilities: List[str]) -> Optional[AgentProfile]:
        candidates = [
            agent for agent in self._agents.values()
            if agent.status == "idle" and all(cap in agent.capabilities for cap in required_capabilities)
        ]
        if not candidates:
            return None
        candidates.sort(key=lambda a: a.current_load)
        return candidates[0]

    def get_all_agents(self) -> List[AgentProfile]:
        return list(self._agents.values())
