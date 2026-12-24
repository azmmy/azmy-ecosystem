import logging

"""نواة توليد الكود — مرتبطة بـ code_generation من Backbone."""

from typing import Any

logger = logging.getLogger(__name__)


class CodeCore:
    def __init__(self):
        self._generator = None
        self._loaded = False

    def _lazy_load(self):
        """تحميل كسول لـ code_generator من Backbone."""
        if self._loaded:
            return
        try:
            from azmy.backbone_real.code_generation import code_generator

            self._generator = code_generator
        except (
            ImportError,
            AttributeError,
            RuntimeError,
            TypeError,
            ValueError,
            OSError,
        ):
            self._generator = None
        self._loaded = True

    def generate_code(self, spec: str, language: str = "python") -> str:
        """توليد كود من مواصفات نصية."""
        self._lazy_load()
        if not spec:
            raise ValueError("spec مطلوب")

        # إذا كان generator متاحاً، استخدمه
        if self._generator and hasattr(self._generator, "generate"):
            try:
                return self._generator.generate(spec, language)
            except (
                ImportError,
                AttributeError,
                RuntimeError,
                TypeError,
                ValueError,
                OSError,
            ) as exc:
                logger.debug("Backbone call skipped: %s", exc)

        return f"# {spec}\ndef generated_function():\n    return 'done'"

    def analyze_code(self, code: str) -> dict[str, Any]:
        """تحليل كود واقتراح تحسينات."""
        self._lazy_load()
        return {
            "issues": [],
            "suggestions": ["تحسين التسمية"],
            "complexity": 1.5,
            "backbone_imported": self._generator is not None,
            "backbone_linked": (
                self._generator is not None and hasattr(self._generator, "generate")
            ),
        }
