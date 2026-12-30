"""CodeAgent Adapter — ربط حقيقي مع backbone Real CodeAgent."""

from typing import Any

from azmy.adapters._errors import AdapterUnavailableError


class CodeAgentAdapter:
    """محول لـ CodeAgent من Backbone مع Lazy Loading وعزل."""

    def __init__(self, *, allow_fallback: bool = True) -> None:
        self._agent = None
        self._loaded = False
        self.allow_fallback: bool = allow_fallback

    def _lazy_load(self):
        """تحميل كسول لـ CodeAgent من Backbone."""
        if self._loaded:
            return
        try:
            from azmy.backbone_real.agents.specialists.code_agent import (
                CodeAgent,
            )

            self._agent = CodeAgent()
        except (
            ImportError,
            AttributeError,
            RuntimeError,
            TypeError,
            ValueError,
            OSError,
        ) as e:
            self._agent = None
            self._load_error = str(e)
            self._agent = None
            self._load_error = str(e)
            if not self.allow_fallback:
                self._loaded = True
                raise AdapterUnavailableError(str(e)) from e
        self._loaded = True

    def process(self, payload: Any, task: str = "analyze") -> dict[str, Any]:
        """
        معالجة كود — واجهة موحدة مع AZMY.

        Args:
            payload: الكود أو المواصفات
            task: المهمة (analyze, generate, refactor)

        Returns:
            Dict مع النتائج + backbone_linked
        """
        self._lazy_load()

        if self._agent and hasattr(self._agent, "process"):
            try:
                result = self._agent.process(payload, task)
                result["backbone_linked"] = True
                return result
            except (
                ImportError,
                AttributeError,
                RuntimeError,
                TypeError,
                ValueError,
                OSError,
            ) as e:
                return {
                    "error": str(e),
                    "backbone_imported": True,
                    "backbone_linked": False,
                    "fallback": True,
                    "fallback_reason": str(e),
                }

        return {
            "description": "تحليل كود (fallback)",
            "task": task,
            "backbone_linked": False,
        }
