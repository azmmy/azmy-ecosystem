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


class _FakeTask:
    def __init__(self, task_id: str) -> None:
        self.task_id = task_id


class _FakeTaskDelegator:
    def __init__(self, registry: _FakeAgentRegistry) -> None:
        self.registry = registry
        self._tasks: dict[str, tuple[str, list[str]]] = {}
        self._counter = 0

    def create_task(self, description: str, capabilities: list[str]) -> _FakeTask:
        self._counter += 1
        task_id = f"task-{self._counter}"
        self._tasks[task_id] = (description, capabilities)
        return _FakeTask(task_id)

    def delegate_task(self, task_id: str) -> str | None:
        _, required = self._tasks[task_id]
        for agent in self.registry.get_all_agents():
            if all(cap in agent.capabilities for cap in required):
                if not hasattr(self, "_assignments"):
                    self._assignments: dict[str, str] = {}
                    self._completed: dict[str, object] = {}
                self._assignments[task_id] = agent.agent_id
                return agent.agent_id
        return None

    def complete_task(self, task_id: str, result: object) -> None:
        if not hasattr(self, "_completed"):
            self._completed = {}
        self._completed[task_id] = result

    def get_task_statistics(self) -> dict[str, int]:
        tasks = getattr(self, "_tasks", {})
        assignments = getattr(self, "_assignments", {})
        completed = getattr(self, "_completed", {})
        return {
            "total": len(tasks),
            "delegated": len(assignments),
            "completed": len(completed),
        }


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


def test_local_task_delegation_delegate_returns_failure_on_unmatched_capabilities(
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

    from azmy.delegation.contracts import AgentSpec, DelegationResult
    from azmy.delegation.local_delegation import LocalTaskDelegation

    delegation = LocalTaskDelegation()
    delegation.register_agent(
        AgentSpec(
            agent_id="agent-1",
            capabilities=("summarize",),
            metadata={"role": "analyst"},
        )
    )

    task = delegation.create_task("Translate document", ["translate"])
    result = delegation.delegate(task.task_id)

    assert isinstance(result, DelegationResult)
    assert result.task_id == task.task_id
    assert result.agent_id is None
    assert result.ok is False
    assert result.error == "no agent matched required capabilities"


def test_local_task_delegation_delegate_complete_and_statistics(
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

    from azmy.delegation.contracts import AgentSpec, DelegationResult
    from azmy.delegation.local_delegation import LocalTaskDelegation

    delegation = LocalTaskDelegation()
    delegation.register_agent(
        AgentSpec(
            agent_id="agent-1",
            capabilities=("summarize", "arabic"),
            metadata={"role": "analyst"},
        )
    )

    task = delegation.create_task("Summarize report", ["summarize"])
    result = delegation.delegate(task.task_id)

    assert isinstance(result, DelegationResult)
    assert result.task_id == task.task_id
    assert result.agent_id == "agent-1"
    assert result.ok is True
    assert result.error is None

    delegation.complete(task.task_id, {"summary": "done"})
    stats = delegation.statistics()

    assert stats == {"total": 1, "delegated": 1, "completed": 1}


def test_local_task_delegation_create_task_raises_without_task_id(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class _TaskWithoutIdDelegator(_FakeTaskDelegator):
        def create_task(self, description: str, capabilities: list[str]) -> object:
            return object()

    reg_mod = types.ModuleType("backbone_agents.orchestration.agent_registry")
    reg_mod.AgentRegistry = _FakeAgentRegistry  # type: ignore[attr-defined]

    del_mod = types.ModuleType("backbone_agents.orchestration.task_delegator")
    del_mod.TaskDelegator = _TaskWithoutIdDelegator  # type: ignore[attr-defined]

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

    from azmy.delegation.local_delegation import LocalTaskDelegation

    delegation = LocalTaskDelegation()

    with pytest.raises(
        RuntimeError,
        match="TaskDelegator.create_task returned no task_id",
    ):
        delegation.create_task("Missing id task", ["summarize"])


def test_local_task_delegation_can_re_register_agent_after_unregister(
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

    delegation.register_agent(
        AgentSpec(
            agent_id="agent-1",
            capabilities=("translate", "arabic"),
            metadata={"role": "translator"},
        )
    )

    agents = delegation._registry.get_all_agents()
    assert len(agents) == 1
    assert agents[0].agent_id == "agent-1"
    assert agents[0].capabilities == ["translate", "arabic"]
    assert agents[0].metadata == {"role": "translator"}


def test_local_task_delegation_create_task_falls_back_to_id(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class _TaskWithIdOnly:
        def __init__(self, task_id: str) -> None:
            self.id = task_id

    class _TaskIdOnlyDelegator(_FakeTaskDelegator):
        def create_task(
            self, description: str, capabilities: list[str]
        ) -> _TaskWithIdOnly:
            self._counter += 1
            task_id = f"legacy-{self._counter}"
            self._tasks[task_id] = (description, capabilities)
            return _TaskWithIdOnly(task_id)

    reg_mod = types.ModuleType("backbone_agents.orchestration.agent_registry")
    reg_mod.AgentRegistry = _FakeAgentRegistry  # type: ignore[attr-defined]

    del_mod = types.ModuleType("backbone_agents.orchestration.task_delegator")
    del_mod.TaskDelegator = _TaskIdOnlyDelegator  # type: ignore[attr-defined]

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

    from azmy.delegation.contracts import DelegationTask
    from azmy.delegation.local_delegation import LocalTaskDelegation

    delegation = LocalTaskDelegation()
    task = delegation.create_task("Fallback task", ["summarize"])

    assert isinstance(task, DelegationTask)
    assert task.task_id == "legacy-1"
    assert task.description == "Fallback task"
    assert task.required_capabilities == ("summarize",)


def test_local_task_delegation_routes_tasks_to_new_capabilities_after_reregister(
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

    from azmy.delegation.contracts import AgentSpec, DelegationResult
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
    delegation.register_agent(
        AgentSpec(
            agent_id="agent-1",
            capabilities=("translate", "arabic"),
            metadata={"role": "translator"},
        )
    )

    old_task = delegation.create_task("Summarize brief", ["summarize"])
    old_result = delegation.delegate(old_task.task_id)
    assert isinstance(old_result, DelegationResult)
    assert old_result.ok is False
    assert old_result.agent_id is None
    assert old_result.error == "no agent matched required capabilities"

    new_task = delegation.create_task("Translate brief", ["translate", "arabic"])
    new_result = delegation.delegate(new_task.task_id)
    assert isinstance(new_result, DelegationResult)
    assert new_result.ok is True
    assert new_result.agent_id == "agent-1"
    assert new_result.error is None


def test_local_task_delegation_passes_none_when_metadata_empty(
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
    recorded_calls: list[tuple[str, list[str], object]] = []
    orig_register = delegation._registry.register

    def _spy_register(
        agent_id: str,
        capabilities: list[str],
        metadata: object = None,
    ) -> None:
        recorded_calls.append((agent_id, list(capabilities), metadata))
        orig_register(agent_id, capabilities, metadata)

    monkeypatch.setattr(delegation._registry, "register", _spy_register)

    delegation.register_agent(
        AgentSpec(
            agent_id="agent-1",
            capabilities=("summarize",),
            metadata={},
        )
    )

    assert recorded_calls == [("agent-1", ["summarize"], None)]


def test_local_task_delegation_complete_and_statistics_after_failed_delegate(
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

    from azmy.delegation.contracts import DelegationResult
    from azmy.delegation.local_delegation import LocalTaskDelegation

    delegation = LocalTaskDelegation()
    task = delegation.create_task("Unmatched task", ["nonexistent-capability"])

    result = delegation.delegate(task.task_id)
    assert isinstance(result, DelegationResult)
    assert result.ok is False
    assert result.agent_id is None
    assert result.error == "no agent matched required capabilities"

    completed = delegation.complete(task.task_id, {"status": "skipped"})
    assert completed is None

    stats = delegation.statistics()
    assert isinstance(stats, dict)
    assert stats["total"] == 1
    assert stats["delegated"] == 0
    assert stats["completed"] == 1
