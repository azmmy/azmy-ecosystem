"""Isolation tests for framework adapter support in CompilersAdapter."""

from __future__ import annotations

import pytest

from azmy.adapters._errors import AdapterUnavailableError
from azmy.compilers import SUPPORTED_FRAMEWORK_ADAPTERS, CompilersAdapter


def test_framework_adapters_fallback_list_and_resolve(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delitem(
        __import__("sys").modules, "backbone_agents.compilers", raising=False
    )
    adapter = CompilersAdapter(allow_fallback=True)
    adapter._loaded = True
    adapter.backbone_linked = False
    adapter._compilers_pkg = None

    assert adapter.list_framework_adapters() == list(SUPPORTED_FRAMEWORK_ADAPTERS)
    assert adapter.resolve_framework_adapter("langchain_compiler") is None


def test_framework_adapters_strict_mode_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    adapter = CompilersAdapter(allow_fallback=False)
    adapter._loaded = True
    adapter.backbone_linked = False
    adapter._load_error = "ImportError: missing backbone"

    with pytest.raises(AdapterUnavailableError):
        adapter.list_framework_adapters()

    with pytest.raises(AdapterUnavailableError):
        adapter.resolve_framework_adapter("crewai_compiler")


def test_framework_adapters_rejects_unknown_name() -> None:
    adapter = CompilersAdapter(allow_fallback=True)
    with pytest.raises(ValueError, match="Unsupported framework adapter"):
        adapter.resolve_framework_adapter("unknown_compiler")
