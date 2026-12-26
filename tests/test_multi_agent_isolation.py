"""Isolation tests for MultiAgentAdapter."""

from __future__ import annotations

import pytest

from azmy.adapters._errors import AdapterUnavailableError
from azmy.multi_agent import (
    SUPPORTED_MULTI_AGENT_MODULES,
    MultiAgentAdapter,
    MultiAgentRequest,
)


def test_multi_agent_fallback_behavior() -> None:
    adapter = MultiAgentAdapter(allow_fallback=True)
    adapter._loaded = True
    adapter.backbone_linked = False
    adapter._pkg = None

    assert len(SUPPORTED_MULTI_AGENT_MODULES) == 10
    assert adapter.list_supported() == list(SUPPORTED_MULTI_AGENT_MODULES)
    assert adapter.resolve_module("coordinator") is None
    result = adapter.run_module(MultiAgentRequest(module_name="consensus"))
    assert result.ok is False
    assert result.module_name == "consensus"


def test_multi_agent_strict_mode_raises() -> None:
    adapter = MultiAgentAdapter(allow_fallback=False)
    adapter._loaded = True
    adapter.backbone_linked = False
    adapter._load_error = "ImportError: missing backbone"

    with pytest.raises(AdapterUnavailableError):
        adapter.list_supported()

    with pytest.raises(AdapterUnavailableError):
        adapter.resolve_module("bus")


def test_multi_agent_rejects_unknown_name() -> None:
    adapter = MultiAgentAdapter(allow_fallback=True)
    with pytest.raises(ValueError, match="Unsupported multi_agent module"):
        adapter.resolve_module("unknown_ma")
