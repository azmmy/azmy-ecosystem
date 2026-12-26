"""CLI Controller — command parsing + dashboard rendering."""
from __future__ import annotations
import json
from typing import Any

from .realtime_monitor import RealtimeMonitor


class CLIController:
    """Parses CLI args and routes to dashboard / workflow / report."""

    def __init__(self) -> None:
        self.monitor = RealtimeMonitor()
        self.monitor.system_status = "active"

    def execute(self, args: list[str]) -> str:
        if not args:
            return "HELP_TEXT"
        cmd = args[0].lower()
        if cmd == "status":
            return self._status()
        if cmd == "run" and len(args) >= 2:
            return self._run(args[1])
        if cmd == "report":
            return self._report()
        return f"Invalid command: {cmd} (usage: status|run|report)"

    def _status(self) -> str:
        return (
            "=== LIVE DASHBOARD ===\n"
            f"System Status : {self.monitor.system_status.upper()}\n"
            f"Active Agents : {len(self.monitor.active_agents)}\n"
            f"Pending Tasks : {self.monitor.pending_tasks}"
        )

    def _run(self, workflow: str) -> str:
        return f"Workflow execution initiated: {workflow}"

    def _report(self) -> str:
        return json.dumps({
            "system_status": self.monitor.system_status,
            "active_agents": len(self.monitor.active_agents),
            "pending_tasks": self.monitor.pending_tasks,
        }, ensure_ascii=False, indent=2)
