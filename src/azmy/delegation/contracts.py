"""Contracts for agent task delegation (backed by backbone_agents.orchestration)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass(frozen=True)
class AgentSpec:
    agent_id: str
    capabilities: tuple[str, ...]
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class DelegationTask:
    task_id: str
    description: str
    required_capabilities: tuple[str, ...]


@dataclass(frozen=True)
class DelegationResult:
    task_id: str
    agent_id: str | None
    ok: bool
    error: str | None = None


class DelegationContract(Protocol):
    def register_agent(self, spec: AgentSpec) -> None: ...
    def unregister_agent(self, agent_id: str) -> bool: ...

    def create_task(
        self, description: str, capabilities: list[str]
    ) -> DelegationTask: ...
    def delegate(self, task_id: str) -> DelegationResult: ...
    def complete(self, task_id: str, result: Any) -> None: ...
    def statistics(self) -> dict[str, Any]: ...
