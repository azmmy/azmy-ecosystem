import logging

"""نواة الفهم السياقي والمجال — مرتبطة بـ domain_dispatcher من Backbone."""

from typing import Any

logger = logging.getLogger(__name__)


class DomainCore:
    def __init__(self, domain: str = "general"):
        self.domain = domain
        self._dispatcher = None
        self._scaffold = None
        self._loaded = False

    def _lazy_load(self):
        """تحميل كسول لـ domain_dispatcher من Backbone."""
        if self._loaded:
            return
        try:
            from azmy.backbone_real.domain import domain_dispatcher, domain_scaffold

            self._dispatcher = domain_dispatcher
            self._scaffold = domain_scaffold
        except (
            ImportError,
            AttributeError,
            RuntimeError,
            TypeError,
            ValueError,
            OSError,
        ):
            self._dispatcher = None
            self._scaffold = None
        self._loaded = True

    def understand_context(self, text: str, domain: str = "general") -> dict[str, Any]:
        """فهم النص في سياقه المجالي."""
        self._lazy_load()
        if not text:
            raise ValueError("text مطلوب")

        result = {
            "entities": ["كيان_عام"],
            "relationships": [],
            "context": f"سياق {domain}",
            "raw_text": text,
            "backbone_imported": self._dispatcher is not None,
            "backbone_linked": (
                self._dispatcher is not None and hasattr(self._dispatcher, "dispatch")
            ),
        }

        # إذا كان dispatcher متاحاً، استخدمه
        if self._dispatcher and hasattr(self._dispatcher, "dispatch"):
            try:
                result = self._dispatcher.dispatch(text, domain)
                result["backbone_linked"] = True  # used successfully
            except (
                ImportError,
                AttributeError,
                RuntimeError,
                TypeError,
                ValueError,
                OSError,
            ) as exc:
                logger.debug("Backbone call skipped: %s", exc)

        return result

    def get_domain_info(self) -> dict[str, Any]:
        """معلومات عن المجال."""
        self._lazy_load()
        return {
            "domain": self.domain,
            "dispatcher_available": self._dispatcher is not None,
            "scaffold_available": self._scaffold is not None,
            "backbone_imported": self._dispatcher is not None,
            "backbone_linked": (
                self._dispatcher is not None and hasattr(self._dispatcher, "dispatch")
            ),
        }
