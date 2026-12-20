"""GitHub Delegation - واجهة حقيقية تستخدم TaskDelegator من Backbone."""
import sys
from pathlib import Path
from typing import Dict, Any, List

sys.path.insert(0, str(Path.home() / "systems/backbone/src"))

from backbone_agents.orchestration.task_delegator import TaskDelegator
from backbone_agents.orchestration.agent_registry import AgentRegistry


class GitHubDelegation:
    """التفويض الحقيقي - يستخدم TaskDelegator من Backbone."""
    
    def __init__(self):
        self._registry = AgentRegistry()
        self._delegator = TaskDelegator(registry=self._registry)
    
    def register_agent(self, agent_id: str, capabilities: list) -> Dict[str, Any]:
        self._registry.register(agent_id, capabilities)
        return {"success": True, "agent_id": agent_id}
    
    def list_agents(self) -> List[str]:
        return self._registry.get_all_agents()
    
    def get_stats(self) -> Dict[str, Any]:
        return {"backbone_connected": True, "agents": len(self.list_agents())}
