"""Isolation tests for azmy.compilers under sys.meta_path blocking."""

from __future__ import annotations

import sys
from importlib.abc import MetaPathFinder
from importlib.machinery import ModuleSpec
from typing import Any

import pytest

from azmy.adapters._errors import AdapterUnavailableError
from azmy.compilers import (
    SUPPORTED_COMPILERS,
    CompilerRequest,
    CompilersAdapter,
)


class _BlockingFinder(MetaPathFinder):
    """Block imports matching prefixes to test lazy/strict isolation."""

    def __init__(self, blocked_prefixes: tuple[str, ...]) -> None:
        self._blocked_prefixes = blocked_prefixes

    def find_spec(
        self,
        fullname: str,
        path: Any,
        target: Any = None,
    ) -> ModuleSpec | None:
        if any(
            fullname == prefix or fullname.startswith(f"{prefix}.")
            for prefix in self._blocked_prefixes
        ):
            raise ImportError(f"Blocked import during isolation test: {fullname}")
        return None


def _block_compilers_backbone(monkeypatch: pytest.MonkeyPatch) -> None:
    prefixes = ("backbone_agents", "azmy.backbone_real")
    for mod_name in list(sys.modules):
        if any(
            mod_name == prefix or mod_name.startswith(f"{prefix}.")
            for prefix in prefixes
        ):
            monkeypatch.delitem(sys.modules, mod_name, raising=False)
    monkeypatch.setattr(sys, "meta_path", [_BlockingFinder(prefixes), *sys.meta_path])


def test_supported_compilers_count() -> None:
    assert len(SUPPORTED_COMPILERS) == 12
    assert "base" in SUPPORTED_COMPILERS
    assert "test_generator" in SUPPORTED_COMPILERS


def test_compilers_adapter_fallback_mode_under_isolation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _block_compilers_backbone(monkeypatch)
    adapter = CompilersAdapter(allow_fallback=True)
    assert adapter.list_registered() == list(SUPPORTED_COMPILERS)
    assert adapter.get_compiler("base") is None
    result = adapter.compile_spec(CompilerRequest(compiler_name="base"))
    assert result.ok is False


def test_compilers_adapter_strict_mode_raises_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _block_compilers_backbone(monkeypatch)
    adapter = CompilersAdapter(allow_fallback=False)
    with pytest.raises(AdapterUnavailableError):
        adapter._lazy_load()
