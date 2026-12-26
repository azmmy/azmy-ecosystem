"""Multi-Agent Reasoning Engines (Wave 69) - stdlib only, lazy exports."""
import importlib

_EXPORTS = {
    "EventLog": "event_log", "Event": "event_log",
    "MessageBus": "bus", "MessageTooLarge": "bus",
    "ConsensusEngine": "consensus", "Decision": "consensus",
    "TaskDecomposer": "decomposer", "SubTask": "decomposer",
    "CyclicDependencyError": "decomposer",
    "MultiAgentCoordinator": "coordinator",
    "MessageSanitizer": "sanitizer", "MessageRejected": "sanitizer",
    "Negotiation": "negotiation", "Outcome": "negotiation",
    "CircuitBreaker": "resilience", "CircuitOpen": "resilience",
    "researcher_specs": "archetypes", "researcher_agents": "archetypes", "ToolError": "archetypes",
    "chunk_text": "chunking",
}
__all__ = sorted(_EXPORTS)
__version__ = "1.0.0"


def __getattr__(name):
    if name in _EXPORTS:
        mod = importlib.import_module(f".{_EXPORTS[name]}", __name__)
        return getattr(mod, name)
    raise AttributeError(name)
