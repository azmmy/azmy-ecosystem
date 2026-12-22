"""azmy.llm_integration — lazy wrapper over backbone llm_integration."""

from __future__ import annotations

from .adapter import LLMIntegrationAdapter
from .contracts import LLMRequest, LLMResponse

__all__ = ["LLMRequest", "LLMResponse", "LLMIntegrationAdapter"]
