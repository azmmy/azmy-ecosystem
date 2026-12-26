"""Realtime Monitor — agent status tracking + JSON export."""
from __future__ import annotations
import json
from typing import Any


class RealtimeMonitor:
    """Tracks agent statuses, pending tasks, and exports dashboard views."""

    def __init__(self) -> None:
        self.active_agents: dict[str, str] = {}
        self.pending_tasks: int = 0
        self.system_status: str = "idle"

    def register_agent(self, agent_id: str, status: str = "idle") -> None:
        self.active_agents[agent_id] = status

    def update_agent_status(self, agent_id: str, status: str) -> None:
        if agent_id in self.active_agents:
            self.active_agents[agent_id] = status

    def increment_pending_tasks(self) -> None:
        self.pending_tasks += 1

    def get_dashboard(self) -> str:
        lines = ["=== LIVE DASHBOARD ==="]
        for aid, status in sorted(self.active_agents.items()):
            lines.append(f"  {aid} ({status})")
        lines.append(f"  Pending Tasks : {self.pending_tasks}")
        return "\n".join(lines)

    def export_json(self) -> str:
        return json.dumps({
            "system_status": self.system_status,
            "active_agents": [
                {"id": aid, "status": st}
                for aid, st in sorted(self.active_agents.items())
            ],
            "pending_tasks": self.pending_tasks,
        }, ensure_ascii=False, indent=2)
