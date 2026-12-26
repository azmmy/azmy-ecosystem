"""LLM Adapter — نقطة الدخول الموحدة."""
from __future__ import annotations
from .config import get_api_key, get_model, get_provider, get_base_url
from .providers import VertexAIProvider, GeminiProvider, OpenAIProvider, OfflineProvider


class LLMAdapter:
    def __init__(self):
        self._provider = None
        self._model = None

    def _init_provider(self):
        if self._provider is not None:
            return
        provider_name = get_provider()
        api_key = get_api_key()
        model = get_model()
        base_url = get_base_url()
        if provider_name == "gemini" and api_key:
            # AQ = Google AI Studio الجديد، ya29 = OAuth
            if api_key.startswith("ya29."):
                self._provider = VertexAIProvider(api_key, model)
            else:
                self._provider = GeminiProvider(api_key, model)
        elif provider_name in ("openai", "openai-compatible") and api_key:
            self._provider = OpenAIProvider(api_key, model, base_url)
        else:
            self._provider = OfflineProvider()
        self._model = model

    def complete(self, prompt: str, **kwargs) -> str:
        self._init_provider()
        return self._provider.complete(prompt, **kwargs)

    @property
    def provider_name(self) -> str:
        self._init_provider()
        return type(self._provider).__name__

    @property
    def model(self) -> str:
        return self._model or get_model()


llm = LLMAdapter()
