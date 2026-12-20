"""Unit + integration tests for azmy.delegation."""

from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock

import pytest

from azmy.delegation.contracts import AgentSpec, DelegationResult
from azmy.delegation.local_delegation import LocalTaskDelegation


class _FakeTask:
    def __init__(self, task_id: str) -> None:
        self.task_id = task_id


class _FakeRegistry:
    def __init__(self) -> None:
        self.agents: dict[str, tuple[list[str], dict[str, Any] | None]] = {}

    def register(self, agent_id, capabilities, metadata=None):
        self.agents[agent_id] = (list(capabilities), metadata)
        return MagicMock()

    def unregister(self, agent_id):
        return self.agents.pop(agent_id, None) is not None

    def get_all_agents(self):
        return list(self.agents.keys())

    def find_by_capability(self, cap):
        return [a for a, (caps, _) in self.agents.items() if cap in caps]


class _FakeDelegator:
    def __init__(self, registry) -> None:
        self.registry = registry
        self._counter = 0
        self.tasks: dict[str, dict] = {}

    def create_task(self, description, capabilities, metadata=None):
        self._counter += 1
        tid = f"t-{self._counter}"
        self.tasks[tid] = {
            "description": description,
            "caps": list(capabilities),
            "done": False,
        }
        return _FakeTask(tid)

    def delegate_task(self, task_id):
        if task_id not in self.tasks:
            return None
        for agent_id, (caps, _) in self.registry.agents.items():
            if any(c in caps for c in self.tasks[task_id]["caps"]):
                return agent_id
        return None

    def complete_task(self, task_id, result):
        if task_id in self.tasks:
            self.tasks[task_id]["done"] = True
            self.tasks[task_id]["result"] = result

    def get_task_statistics(self):
        return {
            "total": len(self.tasks),
            "done": sum(1 for t in self.tasks.values() if t["done"]),
        }


def _patch_loader(monkeypatch) -> None:
    monkeypatch.setattr(
        "azmy.delegation.local_delegation._load_orchestration",
        lambda: (_FakeRegistry, _FakeDelegator),
    )


def test_register_unregister(monkeypatch) -> None:
    _patch_loader(monkeypatch)
    d = LocalTaskDelegation()
    d.register_agent(AgentSpec("a1", ("code", "vision")))
    d.register_agent(AgentSpec("a2", ("audio",)))
    assert d.unregister_agent("a1") is True
    assert d.unregister_agent("a1") is False


def test_create_and_delegate(monkeypatch) -> None:
    _patch_loader(monkeypatch)
    d = LocalTaskDelegation()
    d.register_agent(AgentSpec("a1", ("code",)))
    task = d.create_task("write parser", ["code"])
    res = d.delegate(task.task_id)
    assert isinstance(res, DelegationResult)
    assert res.ok is True
    assert res.agent_id == "a1"


def test_delegate_unknown_task_fails_explicitly(monkeypatch) -> None:
    _patch_loader(monkeypatch)
    d = LocalTaskDelegation()
    res = d.delegate("no-such-task")
    assert res.ok is False
    assert res.agent_id is None
    assert res.error


def test_delegate_no_matching_agent(monkeypatch) -> None:
    _patch_loader(monkeypatch)
    d = LocalTaskDelegation()
    d.register_agent(AgentSpec("a1", ("code",)))
    task = d.create_task("audio synthesis", ["audio"])
    res = d.delegate(task.task_id)
    assert res.ok is False
    assert "no agent" in (res.error or "")


def test_complete_and_stats(monkeypatch) -> None:
    _patch_loader(monkeypatch)
    d = LocalTaskDelegation()
    d.register_agent(AgentSpec("a1", ("code",)))
    task = d.create_task("x", ["code"])
    d.delegate(task.task_id)
    d.complete(task.task_id, {"out": 42})
    stats = d.statistics()
    assert stats["total"] >= 1
    assert stats["done"] >= 1


@pytest.mark.integration
def test_real_backbone_delegation() -> None:
    try:
        d = LocalTaskDelegation()
    except ImportError:
        pytest.skip("backbone_agents not available in this environment")
    d.register_agent(AgentSpec("test-agent", ("test",)))
    task = d.create_task("smoke", ["test"])
    res = d.delegate(task.task_id)
    assert res.task_id == task.task_id
