"""VisionAgent Adapter — ربط حقيقي مع backbone Real VisionAgent."""

from typing import Any

from azmy.adapters._errors import AdapterUnavailableError


class VisionAgentAdapter:
    """محول لـ VisionAgent من Backbone مع Lazy Loading وعزل."""

    def __init__(self, *, allow_fallback: bool = True) -> None:
        self._agent = None
        self._loaded = False
        self.allow_fallback: bool = allow_fallback

    def _lazy_load(self):
        """تحميل كسول لـ VisionAgent من Backbone."""
        if self._loaded:
            return
        try:
            from azmy.backbone_real.agents.specialists.vision_agent import (
                VisionAgent,
            )

            self._agent = VisionAgent()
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
        معالجة صورة/وسائط — واجهة موحدة مع AZMY.

        Args:
            item: الصورة أو المسار
            task: المهمة (analyze, detect, classify)

        Returns:
            Dict مع النتائج + backbone_linked
        """
        self._lazy_load()

        if self._agent and hasattr(self._agent, "process"):
            try:
                result = self._agent.process(item, task)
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

        # Fallback إذا لم يكن Backbone متاحاً
        return {
            "description": "تحليل وسائط (fallback)",
            "task": task,
            "backbone_linked": False,
        }
