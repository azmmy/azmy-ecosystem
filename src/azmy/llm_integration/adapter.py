"""LLMIntegrationAdapter — lazy wrapper over backbone LLMOrchestrator."""

from __future__ import annotations

from typing import Any

from .contracts import LLMRequest, LLMResponse


class LLMIntegrationAdapter:
    """Lazy wrapper over backbone_agents.llm_integration.LLMOrchestrator.

    Backbone reference:
      backbone_agents.llm_integration.LLMOrchestrator(
          api_endpoint: str, api_key: str, max_requests_per_minute: int = 10
      )
      .query(agent_id: str, prompt_data: dict[str, Any]) -> str | None
    """

    backbone_linked: bool = False
    _loaded: bool = False
    _load_error: str | None = None

    def __init__(
        self,
        api_endpoint: str,
        api_key: str,
        max_requests_per_minute: int = 10,
    ) -> None:
        self._api_endpoint = api_endpoint
        self._api_key = api_key
        self._max_rpm = max_requests_per_minute
        self._impl: Any = None

    def _lazy_load(self) -> None:
        if self._loaded:
            return
        self._loaded = True
        try:
            from backbone_agents.llm_integration import LLMOrchestrator

            self._impl = LLMOrchestrator(
                api_endpoint=self._api_endpoint,
                api_key=self._api_key,
                max_requests_per_minute=self._max_rpm,
            )
            self.backbone_linked = True
        except (
            ImportError,
            AttributeError,
            RuntimeError,
            ValueError,
            TypeError,
            TimeoutError,
            OSError,
        ) as e:
            self._load_error = f"{type(e).__name__}: {e}"

    def query(self, request: LLMRequest) -> LLMResponse:
        """Send request via LLMOrchestrator.query. Never raises."""
        if not self._loaded:
            self._lazy_load()
        if not self.backbone_linked:
            return LLMResponse(
                ok=False,
                error=self._load_error or "backbone not linked",
            )
        try:
            text = self._impl.query(request.agent_id, request.to_prompt_data())
        except (
            ImportError,
            AttributeError,
            RuntimeError,
            ValueError,
            TypeError,
            TimeoutError,
            OSError,
        ) as e:
            return LLMResponse(ok=False, error=f"{type(e).__name__}: {e}")
        if text is None:
            return LLMResponse(
                ok=False,
                error=(
                    "backbone LLMOrchestrator.query returned None "
                    "(possible causes: rate limit exceeded, prompt rejected "
                    "by PromptGuard, HTTP failure to api_endpoint, or "
                    "response validation failure; see backbone logs)"
                ),
            )
        return LLMResponse(ok=True, text=text)
