from __future__ import annotations

import importlib
import shutil
from types import SimpleNamespace
from typing import Any

import pytest

from azmy.bridge import backbone_adapter


def _import_optional_trading_agent() -> Any | None:
    """يحاول استيراد trading_agent من backbone_real دون كسر CI عند غيابه."""
    pytest.importorskip(
        "azmy.backbone_real", reason="backbone_real not installed in clean CI"
    )
    for module_path in (
        "azmy.backbone_real.agents.trading_agent",
        "azmy.backbone_real.agents.specialists.trading_agent",
    ):
        try:
            return importlib.import_module(module_path)
        except ModuleNotFoundError:
            continue
    pytest.skip("trading_agent module not exposed in backbone_real")


def test_trading_bridge_falls_back_cleanly_in_isolated_ci(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """يضمن عدم فشل مسار الجسر عند غياب backbone_real والـ CLI."""
    monkeypatch.setattr(
        backbone_adapter,
        "detect_capabilities",
        lambda: SimpleNamespace(found=False),
    )

    def _missing_module(_name: str) -> Any:
        raise ModuleNotFoundError("backbone_real absent")

    monkeypatch.setattr(importlib, "import_module", _missing_module)
    monkeypatch.setattr(shutil, "which", lambda _cmd: None)

    captured: dict[str, object] = {}

    class FakeFallbackBridge:
        def __init__(self, *, reason: str) -> None:
            captured["reason"] = reason

    monkeypatch.setattr(backbone_adapter, "FallbackBridge", FakeFallbackBridge)

    bridge = backbone_adapter.load_backbone_bridge()
    assert isinstance(bridge, FakeFallbackBridge)
    assert captured["reason"] == "neither backbone package nor CLI available"


def test_trading_agent_real_integration_when_available() -> None:
    """اختبار تكامل مشروط يعمل فقط عند توفر trading_agent في البيئة."""
    mod = _import_optional_trading_agent()
    agent_cls = getattr(mod, "TradingAgent", None)
    assert agent_cls is not None
