"""Invocation contracts and execution records across isolated kernels, pipes, and agents."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from uuid import uuid4


@dataclass
class AgentInvocation:
    """Represents a single isolated invocation routed through a pipe to an agent/add-on."""

    source_kernel: str
    target_addon: str
    agent_name: str
    payload: Dict[str, Any]
    invocation_id: str = field(default_factory=lambda: uuid4().hex[:12])
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    status: str = "pending"
    result: Optional[Any] = None
    error: Optional[str] = None

    def mark_ok(self, result: Any) -> "AgentInvocation":
        self.status = "ok"
        self.result = result
        return self

    def mark_blocked(self, reason: str) -> "AgentInvocation":
        self.status = "blocked"
        self.error = reason
        return self

    def mark_error(self, reason: str) -> "AgentInvocation":
        self.status = "error"
        self.error = reason
        return self

    def to_dict(self) -> Dict[str, Any]:
        return {
            "invocation_id": self.invocation_id,
            "created_at": self.created_at,
            "source_kernel": self.source_kernel,
            "target_addon": self.target_addon,
            "agent_name": self.agent_name,
            "status": self.status,
            "result": self.result,
            "error": self.error,
        }
