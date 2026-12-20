"""Local task delegation backed by backbone_agents.orchestration."""

from __future__ import annotations

import importlib
from typing import Any

from .contracts import AgentSpec, DelegationResult, DelegationTask


def _load_orchestration():
    reg_mod = importlib.import_module("backbone_agents.orchestration.agent_registry")
    del_mod = importlib.import_module("backbone_agents.orchestration.task_delegator")
    return reg_mod.AgentRegistry, del_mod.TaskDelegator


class LocalTaskDelegation:
    def __init__(self) -> None:
        AgentRegistry, TaskDelegator = _load_orchestration()
        self._registry = AgentRegistry()
        self._delegator = TaskDelegator(self._registry)

    def register_agent(self, spec: AgentSpec) -> None:
        self._registry.register(
            spec.agent_id, list(spec.capabilities), spec.metadata or None
        )

    def unregister_agent(self, agent_id: str) -> bool:
        return bool(self._registry.unregister(agent_id))

    def create_task(self, description: str, capabilities: list[str]) -> DelegationTask:
        task = self._delegator.create_task(description, list(capabilities))
        task_id = getattr(task, "task_id", None) or getattr(task, "id", None)
        if task_id is None:
            raise RuntimeError("TaskDelegator.create_task returned no task_id")
        return DelegationTask(
            task_id=str(task_id),
            description=description,
            required_capabilities=tuple(capabilities),
        )

    def delegate(self, task_id: str) -> DelegationResult:
        agent_id = self._delegator.delegate_task(task_id)
        if agent_id is None:
            return DelegationResult(
                task_id=task_id,
                agent_id=None,
                ok=False,
                error="no agent matched required capabilities",
            )
        return DelegationResult(task_id=task_id, agent_id=str(agent_id), ok=True)

    def complete(self, task_id: str, result: Any) -> None:
        self._delegator.complete_task(task_id, result)

    def statistics(self) -> dict[str, Any]:
        return dict(self._delegator.get_task_statistics())
