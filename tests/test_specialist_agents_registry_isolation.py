"""Isolation tests for SpecialistAgentRegistry."""

from __future__ import annotations

import pytest

from azmy.adapters._errors import AdapterUnavailableError
from azmy.agents import SPECIALIST_AGENTS, SpecialistAgentRegistry


def test_specialist_agents_count_and_fallback() -> None:
    assert len(SPECIALIST_AGENTS) == 33
    registry = SpecialistAgentRegistry(allow_fallback=True)
    registry._loaded = True
    registry.backbone_linked = False
    registry._agents_pkg = None

    assert registry.list_specialists() == list(SPECIALIST_AGENTS)
    assert registry.resolve("code_agent") is None


def test_specialist_agents_strict_mode_raises() -> None:
    registry = SpecialistAgentRegistry(allow_fallback=False)
    registry._loaded = True
    registry.backbone_linked = False
    registry._load_error = "ImportError: missing backbone"

    with pytest.raises(AdapterUnavailableError):
        registry.list_specialists()

    with pytest.raises(AdapterUnavailableError):
        registry.resolve("vision_agent")


def test_specialist_agents_rejects_unknown_agent() -> None:
    registry = SpecialistAgentRegistry(allow_fallback=True)
    with pytest.raises(ValueError, match="Unknown specialist agent"):
        registry.resolve("nonexistent_agent")
