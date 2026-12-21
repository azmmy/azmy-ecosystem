from __future__ import annotations

import builtins
import importlib
import sys
from typing import Any

import pytest

from azmy.adapters.agent_contract_adapter import AgentContractAdapter
from azmy.adapters.health_monitor_adapter import HealthMonitorAdapter


def _block_backbone_real_imports(monkeypatch: pytest.MonkeyPatch) -> None:
    real_import = builtins.__import__
    for name in [
        m
        for m in sys.modules
        if m == "azmy.backbone_real" or m.startswith("azmy.backbone_real.")
    ]:
        monkeypatch.delitem(sys.modules, name, raising=False)

    def _guarded_import(name, globals=None, locals=None, fromlist=(), level=0) -> Any:
        if name == "azmy.backbone_real" or name.startswith("azmy.backbone_real."):
            raise ModuleNotFoundError(f"Blocked optional dependency: {name}")
        return real_import(name, globals, locals, fromlist, level)

    monkeypatch.setattr(builtins, "__import__", _guarded_import)


def test_health_monitor_adapter_fallback_when_backbone_real_absent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _block_backbone_real_imports(monkeypatch)
    adapter = HealthMonitorAdapter()
    result = adapter.check_system()
    assert adapter._loaded is True
    assert adapter._agent is None
    assert adapter.backbone_linked is False
    assert isinstance(adapter._load_error, str) and adapter._load_error.strip()
    assert result["healthy"] is False
    assert result["fallback"] is True
    assert result["backbone_linked"] is False
    assert result["error"] == adapter._load_error


def test_agent_contract_adapter_fallback_when_backbone_real_absent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _block_backbone_real_imports(monkeypatch)
    adapter = AgentContractAdapter()
    result = adapter.validate({"sample": "payload"})
    assert adapter._loaded is True
    assert adapter._contract is None
    assert adapter.backbone_linked is False
    assert isinstance(adapter._load_error, str) and adapter._load_error.strip()
    assert result["fallback"] is True
    assert result["backbone_linked"] is False
    assert result["error"] == adapter._load_error


def test_adapters_import_without_triggering_backbone_real(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _block_backbone_real_imports(monkeypatch)
    assert importlib.import_module(
        "azmy.adapters.health_monitor_adapter"
    ).HealthMonitorAdapter
    assert importlib.import_module(
        "azmy.adapters.agent_contract_adapter"
    ).AgentContractAdapter
