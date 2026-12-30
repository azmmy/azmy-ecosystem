"""AudioAgent Adapter — ربط حقيقي مع backbone Real AudioAgent."""

from typing import Any

from azmy.adapters._errors import AdapterUnavailableError


class AudioAgentAdapter:
    """محول لـ AudioAgent من Backbone مع Lazy Loading وعزل."""

    def __init__(self, *, allow_fallback: bool = True) -> None:
        self._agent: Any | None = None
        self._loaded: bool = False
        self.allow_fallback: bool = allow_fallback
        self._load_error: str | None = None

    def _lazy_load(self) -> None:
        """تحميل كسول لـ AudioAgent من Backbone."""
        if self._loaded:
            return
        try:
            from azmy.backbone_real.agents.specialists.audio_agent import (
                AudioAgent,  # type: ignore[import-not-found]
            )

            self._agent = AudioAgent()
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

    def process(self, item: Any, task: str = "analyze") -> dict[str, Any]:
        """
        معالجة صوت/وسائط — واجهة موحدة مع AZMY.

        Args:
            item: الملف الصوتي أو المسار
            task: المهمة (analyze, transcribe, classify)

        Returns:
            Dict مع النتائج + backbone_linked
        """
        self._lazy_load()

        if self._agent and hasattr(self._agent, "process"):
            try:
                result = self._agent.process(item, task)
                if isinstance(result, dict):
                    result["backbone_linked"] = True
                    return result
                return {
                    "result": result,
                    "task": task,
                    "backbone_linked": True,
                }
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
                    "backbone_linked": True,
                    "fallback": True,
                }

        # Fallback إذا لم يكن Backbone متاحاً
        return {
            "description": "تحليل صوتي (fallback)",
            "task": task,
            "backbone_linked": False,
        }
