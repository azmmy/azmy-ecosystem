"""Isolation tests for ReverseEngineAdapter."""

from __future__ import annotations

import pytest

from azmy.adapters._errors import AdapterUnavailableError
from azmy.reverse_engine import (
    SUPPORTED_REVERSE_ENGINE_MODULES,
    ReverseEngineAdapter,
    ReverseEngineRequest,
)


def test_reverse_engine_fallback_behavior() -> None:
    adapter = ReverseEngineAdapter(allow_fallback=True)
    adapter._loaded = True
    adapter.backbone_linked = False
    adapter._pkg = None

    assert adapter.list_supported() == list(SUPPORTED_REVERSE_ENGINE_MODULES)
    assert adapter.resolve_module("dependency_analyzer") is None
    result = adapter.run_module(ReverseEngineRequest(module_name="scope_extractor"))
    assert result.ok is False
    assert result.module_name == "scope_extractor"


def test_reverse_engine_strict_mode_raises() -> None:
    adapter = ReverseEngineAdapter(allow_fallback=False)
    adapter._loaded = True
    adapter.backbone_linked = False
    adapter._load_error = "ImportError: missing backbone"

    with pytest.raises(AdapterUnavailableError):
        adapter.list_supported()

    with pytest.raises(AdapterUnavailableError):
        adapter.resolve_module("reverse_engine")


def test_reverse_engine_rejects_unknown_name() -> None:
    adapter = ReverseEngineAdapter(allow_fallback=True)
    with pytest.raises(ValueError, match="Unsupported reverse engine module"):
        adapter.resolve_module("unknown_re")
