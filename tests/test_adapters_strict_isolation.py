"""Strict isolation tests for backbone agent adapters."""

from __future__ import annotations

import builtins
import sys
from typing import Any

import pytest

from azmy.adapters._errors import AdapterUnavailableError
from azmy.adapters.agent_contract_adapter import AgentContractAdapter
from azmy.adapters.audio_agent_adapter import AudioAgentAdapter
from azmy.adapters.audit_release_agent_adapter import AuditReleaseAgentAdapter
from azmy.adapters.code_agent_adapter import CodeAgentAdapter
from azmy.adapters.health_monitor_adapter import HealthMonitorAdapter
from azmy.adapters.vision_agent_adapter import VisionAgentAdapter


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


@pytest.mark.parametrize(
    ("factory", "invoke"),
    [
        (
            lambda: HealthMonitorAdapter(allow_fallback=False),
            lambda adapter: adapter.check_system(),
        ),
        (
            lambda: AgentContractAdapter(allow_fallback=False),
            lambda adapter: adapter.validate({"sample": "payload"}),
        ),
        (
            lambda: VisionAgentAdapter(allow_fallback=False),
            lambda adapter: adapter.process("sample.png", task="analyze"),
        ),
        (
            lambda: CodeAgentAdapter(allow_fallback=False),
            lambda adapter: adapter.process("print(1)", task="analyze"),
        ),
        (
            lambda: AuditReleaseAgentAdapter(allow_fallback=False),
            lambda adapter: adapter.process(".", task="audit"),
        ),
        (
            lambda: AudioAgentAdapter(allow_fallback=False),
            lambda adapter: adapter.process("sample.wav", task="analyze"),
        ),
    ],
)
def test_agent_adapters_strict_mode_raises_unavailable_error(
    monkeypatch: pytest.MonkeyPatch,
    factory,
    invoke,
) -> None:
    _block_backbone_real_imports(monkeypatch)
    adapter = factory()
    with pytest.raises(AdapterUnavailableError):
        invoke(adapter)
    assert adapter._loaded is True
