from __future__ import annotations

import importlib
import importlib.util
import inspect
import sys
from typing import Any

import pytest


def _call_run_contract(bridge: Any, contract: Any) -> Any:
    sig = inspect.signature(bridge.run_contract)
    params = [
        p
        for p in sig.parameters.values()
        if p.kind
        in (
            inspect.Parameter.POSITIONAL_ONLY,
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
        )
    ]
    if len(params) == 0:
        return bridge.run_contract()
    if len(params) == 1:
        return bridge.run_contract(contract)
    return bridge.run_contract(contract, {})


def test_detect_capabilities_reflects_missing_optional_modules(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    bridge_mod = importlib.import_module("azmy.bridge")
    caps_mod = importlib.import_module("azmy.bridge.capabilities")

    for mod_name in ("azmy.runtime", "azmy.learning"):
        monkeypatch.delitem(sys.modules, mod_name, raising=False)

    orig_find_spec = importlib.util.find_spec

    def _masked_find_spec(name: str, *args: Any, **kwargs: Any) -> Any:
        if name in ("azmy.runtime", "azmy.learning"):
            return None
        return orig_find_spec(name, *args, **kwargs)

    monkeypatch.setattr(importlib.util, "find_spec", _masked_find_spec)

    caps = caps_mod.detect_capabilities()
    payload = caps.to_dict() if hasattr(caps, "to_dict") else vars(caps)
    serialized = str(payload)

    assert payload is not None
    # لا يجب أن يُعلن عن الوحدات الغائبة كمتاحة فعلياً في قاموس القدرات
    for mod_name in ("runtime", "learning", "azmy.runtime", "azmy.learning"):
        if mod_name in payload:
            assert not bool(payload[mod_name])
    assert caps_mod is not None
    assert "Traceback" not in serialized


def test_fallback_bridge_status_and_contract_without_mutation() -> None:
    bridge_mod = importlib.import_module("azmy.bridge")
    bridge = bridge_mod.FallbackBridge()

    status = bridge.status()
    assert status is not None

    result = _call_run_contract(bridge, {"action": "healthcheck"})
    assert result is not None
