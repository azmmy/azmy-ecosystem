from __future__ import annotations

import importlib
import importlib.machinery
import importlib.util
import sys
import types
from typing import Any

import pytest


def _bridge_module_status(module_name: str) -> tuple[bool, str | None]:
    """قراءة صريحة لحالة التوفر عبر الجسر إن وُجدت دالة فحص، وإلا التحقق عبر find_spec."""
    bridge = importlib.import_module("azmy.bridge")
    for fn_name in ("module_status", "check_module", "probe_module", "is_available"):
        fn = getattr(bridge, fn_name, None)
        if callable(fn):
            try:
                res = fn(module_name)
            except TypeError:
                continue
            if isinstance(res, dict):
                return bool(res.get("available", False)), res.get("reason")
            if isinstance(res, bool):
                return res, None if res else f"unavailable:{module_name}"

    try:
        spec = importlib.util.find_spec(module_name)
    except (ImportError, ValueError, ModuleNotFoundError) as exc:
        return False, f"{type(exc).__name__}:{exc}"
    if spec is None:
        return False, f"missing:{module_name}"
    return True, None


@pytest.mark.parametrize("mod_name", ["azmy.runtime", "azmy.learning"])
def test_bridge_reports_missing_optional_modules_explicitly(
    monkeypatch: pytest.MonkeyPatch, mod_name: str
) -> None:
    monkeypatch.delitem(sys.modules, mod_name, raising=False)

    def _missing_spec(name: str, *args: Any, **kwargs: Any) -> Any:
        if name == mod_name:
            raise ModuleNotFoundError(f"No module named '{name}'")
        return None

    monkeypatch.setattr(importlib.util, "find_spec", _missing_spec)

    available, reason = _bridge_module_status(mod_name)
    assert available is False
    assert reason is not None and mod_name in reason


@pytest.mark.parametrize("mod_name", ["azmy.runtime", "azmy.learning"])
def test_bridge_reports_available_optional_modules_when_present(
    monkeypatch: pytest.MonkeyPatch, mod_name: str
) -> None:
    fake_mod = types.ModuleType(mod_name)
    monkeypatch.setitem(sys.modules, mod_name, fake_mod)

    fake_spec = importlib.machinery.ModuleSpec(name=mod_name, loader=None)
    monkeypatch.setattr(
        importlib.util,
        "find_spec",
        lambda name, *a, **kw: fake_spec if name == mod_name else None,
    )

    available, reason = _bridge_module_status(mod_name)
    assert available is True
    assert reason is None
