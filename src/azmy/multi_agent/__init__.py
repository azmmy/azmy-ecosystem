"""Lazy multi_agent adapter exports for azmy."""

from .adapter import MultiAgentAdapter
from .contracts import (
    SUPPORTED_MULTI_AGENT_MODULES,
    MultiAgentRequest,
    MultiAgentResult,
)

__all__ = [
    "SUPPORTED_MULTI_AGENT_MODULES",
    "MultiAgentAdapter",
    "MultiAgentRequest",
    "MultiAgentResult",
]
