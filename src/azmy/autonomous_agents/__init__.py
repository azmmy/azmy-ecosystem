"""Lazy public autonomous_agents API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "AgentCodeGenerator": (
        "azmy.backbone_real.autonomous_agents.agent_code_generator"
    ),
    "AutonomousAgentRegistry": (
        "azmy.backbone_real.autonomous_agents.agent_registry"
    ),
    "AgentSpec": "azmy.backbone_real.autonomous_agents.agent_spec_parser",
    "AgentSpecParser": (
        "azmy.backbone_real.autonomous_agents.agent_spec_parser"
    ),
    "ValidationReport": "azmy.backbone_real.autonomous_agents.agent_validator",
    "AgentValidator": "azmy.backbone_real.autonomous_agents.agent_validator",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
