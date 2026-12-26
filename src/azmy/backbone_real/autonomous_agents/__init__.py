"""
Autonomous Agents Module - محركات توليد الوكلاء المستقلين
"""

__all__ = [
    "AgentSpecParser", "AgentSpec",
    "AgentCodeGenerator",
    "AgentValidator", "ValidationReport",
    "AutonomousAgentRegistry"
]
__version__ = "1.0.0"

from importlib import import_module as _import_module

_LAZY_EXPORTS = {
    "AgentSpecParser": (".agent_spec_parser", "AgentSpecParser"),
    "AgentSpec": (".agent_spec_parser", "AgentSpec"),
    "AgentCodeGenerator": (".agent_code_generator", "AgentCodeGenerator"),
    "AgentValidator": (".agent_validator", "AgentValidator"),
    "ValidationReport": (".agent_validator", "ValidationReport"),
    "AutonomousAgentRegistry": (".agent_registry", "AutonomousAgentRegistry"),
}

__all__ = list(_LAZY_EXPORTS.keys())


def __getattr__(name: str):
    target = _LAZY_EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    mod = _import_module(target[0], package=__name__)
    value = getattr(mod, target[1])
    globals()[name] = value
    return value
