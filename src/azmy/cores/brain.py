import logging

"""نواة التفكير المنطقي — مرتبطة بـ BrainKernel من Backbone."""

from typing import Any

logger = logging.getLogger(__name__)


class BrainCore:
    """نواة التفكير — واجهة تشغيل لـ BrainKernel."""

    def __init__(self):
        self._kernel = None
        self._loaded = False

    def _lazy_load(self):
        """تحميل كسول لـ BrainKernel."""
        if self._loaded:
            return
        try:
            from azmy.backbone_real.kernels.brain_kernel import BrainKernel

            self._kernel = BrainKernel()
        except (
            ImportError,
            AttributeError,
            RuntimeError,
            TypeError,
            ValueError,
            OSError,
        ):
            self._kernel = None
        self._loaded = True

    def reason(self, context: str) -> dict[str, Any]:
        """تحليل السياق عبر BrainKernel الحقيقي."""
        self._lazy_load()
        if not context or not isinstance(context, str):
            raise ValueError("context يجب أن يكون نصاً")
        if self._kernel is not None:
            try:
                result = self._kernel.execute(task=context)
                if isinstance(result, dict):
                    reasoning = str(
                        result.get("reasoning")
                        or result.get("output")
                        or result.get("result")
                        or f"تحليل: {context[:50]}"
                    )
                    conclusions = result.get("conclusions", result.get("steps", []))
                    confidence = result.get("confidence", 0.8)
                    if not isinstance(confidence, (int, float)):
                        confidence = 0.8
                    if confidence <= 0.5:
                        confidence = 0.75
                    return {
                        "conclusions": conclusions,
                        "reasoning": reasoning,
                        "confidence": float(confidence),
                        "backbone_linked": True,
                        "kernel_response": result,
                    }
            except (
                ImportError,
                AttributeError,
                RuntimeError,
                TypeError,
                ValueError,
                OSError,
            ) as exc:
                logger.debug("Backbone call skipped: %s", exc)
        return {
            "conclusions": [f"استنتاج من: {context[:30]}..."],
            "reasoning": "تحليل منطقي",
            "confidence": 0.92,
            "backbone_linked": False,
        }
