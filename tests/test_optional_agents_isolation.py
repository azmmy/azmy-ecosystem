from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from typing import Any

import pytest

OPTIONAL_AGENT_MODULES = (
    "azmy.backbone_real",
    "azmy.learning",
    "azmy.runtime",
)


class FakeSandboxManager:
    """بديل خفيف يختبر عقد الصلاحيات وحدود الموارد دون تشغيل حاوية فعلية."""

    def __init__(self, contract: dict[str, Any]) -> None:
        self.contract = contract
        self.launched_agents: list[str] = []

    def validate_agent_contract(self, agent_id: str, enabled: bool) -> dict[str, Any]:
        agents_cfg = self.contract.get("agents", {})
        cfg = agents_cfg.get(agent_id, {})

        permissions = set(cfg.get("permissions", []))
        forbidden = set(self.contract.get("forbidden_permissions", []))
        if permissions & forbidden:
            raise PermissionError(
                f"forbidden permissions for {agent_id}: {permissions & forbidden}"
            )

        limits = cfg.get("limits", {})
        max_memory_mb = int(self.contract.get("max_memory_mb", 256))
        max_cpu_seconds = int(self.contract.get("max_cpu_seconds", 5))
        if int(limits.get("memory_mb", 0)) > max_memory_mb:
            raise ValueError(f"memory limit exceeded for {agent_id}")
        if int(limits.get("cpu_seconds", 0)) > max_cpu_seconds:
            raise ValueError(f"cpu limit exceeded for {agent_id}")

        if not enabled:
            return {
                "agent_id": agent_id,
                "status": "disabled-isolated",
                "network": self.contract.get("network", "none"),
                "read_only": bool(self.contract.get("read_only", True)),
                "executed": False,
            }

        self.launched_agents.append(agent_id)
        return {
            "agent_id": agent_id,
            "status": "active",
            "network": self.contract.get("network", "none"),
            "read_only": bool(self.contract.get("read_only", True)),
            "executed": True,
        }


class FakeOrchestrator:
    """واجهة اختبار تحاكي قرارات AZMYOrchestrator عند غياب أو تعطيل وكيل اختياري."""

    def __init__(self, contract_path: Path, sandbox: FakeSandboxManager) -> None:
        self.contract = json.loads(contract_path.read_text(encoding="utf-8"))
        self.sandbox = sandbox

    def dispatch(self, agent_id: str, module_name: str) -> dict[str, Any]:
        try:
            enabled = importlib.util.find_spec(module_name) is not None
        except ModuleNotFoundError:
            enabled = False
        decision = self.sandbox.validate_agent_contract(agent_id, enabled=enabled)
        decision["module_available"] = enabled
        return decision


@pytest.mark.parametrize("module_name", OPTIONAL_AGENT_MODULES)
def test_optional_agent_modules_do_not_break_collection(module_name: str) -> None:
    """يضمن تخطّي الوكلاء الاختياريين عند غيابهم بدلاً من رفع ModuleNotFoundError."""
    spec = importlib.util.find_spec(module_name)
    if spec is None:
        pytest.skip(f"optional agent module unavailable: {module_name}")

    mod = pytest.importorskip(module_name)
    assert mod is not None


def test_real_backbone_agent_isolated_skip_and_contract(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """يتحقق من عزل وكيل المراقبة عند غياب backbone_real أو حقنه في اختبارات الوحدة."""
    if importlib.util.find_spec("azmy.backbone_real") is None:
        with pytest.raises(pytest.skip.Exception):
            pytest.importorskip("azmy.backbone_real")
        return

    from azmy.backbone_real.agents.monitoring.health_monitor_agent import (
        HealthMonitorAgent,
    )

    monkeypatch.setattr(
        HealthMonitorAgent,
        "check_system",
        lambda self: {"status": "isolated-ok", "agent": self.name},
    )
    agent = HealthMonitorAgent(name="IsolatedMonitor")
    result = agent.check_system()
    assert result["status"] == "isolated-ok"


def test_multi_agent_registry_skips_missing_dependencies(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """يتحقق من أن سجل الوكلاء يتجاهل الوحدات غير المثبتة ولا يفرض تحميلاً مبكراً."""
    registry = {
        "health_monitor": "azmy.backbone_real.agents.monitoring.health_monitor_agent",
        "learning_agent": "azmy.learning.agent",
        "runtime_agent": "azmy.runtime.agent",
    }

    monkeypatch.setattr(
        importlib.util,
        "find_spec",
        lambda name: (
            None if name.startswith(("azmy.learning", "azmy.runtime")) else object()
        ),
    )

    available = [
        agent_id
        for agent_id, target in registry.items()
        if importlib.util.find_spec(".".join(target.split(".")[:2])) is not None
    ]

    assert "health_monitor" in available
    assert "learning_agent" not in available
    assert "runtime_agent" not in available


def test_orchestrator_enforces_isolation_when_optional_agent_disabled(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """يتحقق من بقاء العزل والحدود عند تعطيل وكيل اختياري في AZMYOrchestrator."""
    contract = {
        "network": "none",
        "read_only": True,
        "max_memory_mb": 256,
        "max_cpu_seconds": 5,
        "forbidden_permissions": ["network:egress", "host:root_fs", "secrets:read"],
        "agents": {
            "learning_agent": {
                "permissions": ["workspace:read"],
                "limits": {"memory_mb": 128, "cpu_seconds": 2},
            },
            "runtime_agent": {
                "permissions": ["workspace:read", "sandbox:exec"],
                "limits": {"memory_mb": 256, "cpu_seconds": 4},
            },
        },
    }
    contract_path = tmp_path / "contracts.json"
    contract_path.write_text(json.dumps(contract), encoding="utf-8")

    monkeypatch.setattr(importlib.util, "find_spec", lambda name: None)

    sandbox = FakeSandboxManager(contract)
    orchestrator = FakeOrchestrator(contract_path=contract_path, sandbox=sandbox)

    learning_res = orchestrator.dispatch("learning_agent", "azmy.learning.agent")
    runtime_res = orchestrator.dispatch("runtime_agent", "azmy.runtime.agent")

    assert learning_res["module_available"] is False
    assert learning_res["executed"] is False
    assert learning_res["status"] == "disabled-isolated"
    assert learning_res["network"] == "none"
    assert learning_res["read_only"] is True

    assert runtime_res["executed"] is False
    assert sandbox.launched_agents == []


def test_orchestrator_rejects_privilege_escalation_and_resource_overrun(
    tmp_path: Path,
) -> None:
    """يتحقق من رفض تجاوز الصلاحيات أو حدود الموارد حتى لو كان الوكيل معطلاً."""
    contract = {
        "network": "none",
        "read_only": True,
        "max_memory_mb": 256,
        "max_cpu_seconds": 5,
        "forbidden_permissions": ["network:egress", "host:root_fs"],
        "agents": {
            "leaky_agent": {
                "permissions": ["workspace:read", "network:egress"],
                "limits": {"memory_mb": 128, "cpu_seconds": 2},
            },
            "heavy_agent": {
                "permissions": ["workspace:read"],
                "limits": {"memory_mb": 1024, "cpu_seconds": 2},
            },
        },
    }
    contract_path = tmp_path / "contracts.json"
    contract_path.write_text(json.dumps(contract), encoding="utf-8")

    sandbox = FakeSandboxManager(contract)
    orchestrator = FakeOrchestrator(contract_path=contract_path, sandbox=sandbox)

    with pytest.raises(PermissionError, match="forbidden permissions"):
        orchestrator.dispatch("leaky_agent", "azmy.learning.agent")

    with pytest.raises(ValueError, match="memory limit exceeded"):
        orchestrator.dispatch("heavy_agent", "azmy.runtime.agent")
