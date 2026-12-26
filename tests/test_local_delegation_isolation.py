from __future__ import annotations

import sys
import types

import pytest


class _FakeAgentProfile:
    def __init__(
        self,
        agent_id: str,
        capabilities: list[str],
        metadata: dict[str, object] | None = None,
    ) -> None:
        self.agent_id = agent_id
        self.capabilities = capabilities
        self.metadata = metadata or {}
        self.status = "idle"
        self.current_load = 0.0


class _FakeAgentRegistry:
    def __init__(self) -> None:
        self._agents: dict[str, _FakeAgentProfile] = {}

    def register(
        self,
        agent_id: str,
        capabilities: list[str],
        metadata: dict[str, object] | None = None,
    ) -> _FakeAgentProfile:
        profile = _FakeAgentProfile(agent_id, capabilities, metadata)
        self._agents[agent_id] = profile
        return profile

    def unregister(self, agent_id: str) -> bool:
        return self._agents.pop(agent_id, None) is not None

    def get_all_agents(self) -> list[_FakeAgentProfile]:
        return list(self._agents.values())


class _FakeTaskDelegator:
    def __init__(self, registry: _FakeAgentRegistry) -> None:
        self.registry = registry


def test_local_task_delegation_starts_with_empty_registry_and_registers_one_agent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    reg_mod = types.ModuleType("backbone_agents.orchestration.agent_registry")
    reg_mod.AgentRegistry = _FakeAgentRegistry  # type: ignore[attr-defined]

    del_mod = types.ModuleType("backbone_agents.orchestration.task_delegator")
    del_mod.TaskDelegator = _FakeTaskDelegator  # type: ignore[attr-defined]

    monkeypatch.setitem(
        sys.modules,
        "backbone_agents.orchestration.agent_registry",
        reg_mod,
    )
    monkeypatch.setitem(
        sys.modules,
        "backbone_agents.orchestration.task_delegator",
        del_mod,
    )

    from azmy.delegation.contracts import AgentSpec
    from azmy.delegation.local_delegation import LocalTaskDelegation

    delegation = LocalTaskDelegation()
    assert delegation._registry.get_all_agents() == []

    spec = AgentSpec(
        agent_id="agent-1",
        capabilities=("summarize",),
        metadata={"role": "analyst"},
    )
    delegation.register_agent(spec)
    agents = delegation._registry.get_all_agents()

    assert len(agents) == 1
    assert agents[0].agent_id == "agent-1"
    assert agents[0].capabilities == ["summarize"]
    assert agents[0].metadata == {"role": "analyst"}


def test_local_task_delegation_unregister_agent_returns_bool(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    reg_mod = types.ModuleType("backbone_agents.orchestration.agent_registry")
    reg_mod.AgentRegistry = _FakeAgentRegistry  # type: ignore[attr-defined]

    del_mod = types.ModuleType("backbone_agents.orchestration.task_delegator")
    del_mod.TaskDelegator = _FakeTaskDelegator  # type: ignore[attr-defined]

    monkeypatch.setitem(
        sys.modules,
        "backbone_agents.orchestration.agent_registry",
        reg_mod,
    )
    monkeypatch.setitem(
        sys.modules,
        "backbone_agents.orchestration.task_delegator",
        del_mod,
    )

    from azmy.delegation.contracts import AgentSpec
    from azmy.delegation.local_delegation import LocalTaskDelegation

    delegation = LocalTaskDelegation()
    delegation.register_agent(
        AgentSpec(
            agent_id="agent-1",
            capabilities=("summarize",),
            metadata={"role": "analyst"},
        )
    )

    assert delegation.unregister_agent("agent-1") is True
    assert delegation._registry.get_all_agents() == []
    assert delegation.unregister_agent("missing-agent") is False
