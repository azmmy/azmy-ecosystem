"""AudioAgent Adapter — ربط حقيقي مع backbone Real AudioAgent."""

from typing import Any, Dict, Optional


class AudioAgentAdapter:
    """محول لـ AudioAgent من Backbone مع Lazy Loading وعزل."""

    def __init__(self) -> None:
        self._agent: Optional[Any] = None
        self._loaded: bool = False
        self._load_error: Optional[str] = None

    def _lazy_load(self) -> None:
        """تحميل كسول لـ AudioAgent من Backbone."""
        if self._loaded:
            return
        try:
            from azmy.backbone_real.agents.specialists.audio_agent import AudioAgent  # type: ignore[import-not-found]

            self._agent = AudioAgent()
        except Exception as e:
            self._agent = None
            self._load_error = str(e)
        self._loaded = True

    def process(self, item: Any, task: str = "analyze") -> Dict[str, Any]:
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
            except Exception as e:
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
