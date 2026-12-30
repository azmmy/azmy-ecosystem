"""AuditReleaseAgent Adapter — توحيد run() → process() مع عزل."""

from typing import Any

from azmy.adapters._errors import AdapterUnavailableError


class AuditReleaseAgentAdapter:
    """محول لـ AuditReleaseAgent من Backbone مع توحيد الواجهة."""

    def __init__(self, *, allow_fallback: bool = True) -> None:
        self._agent = None
        self._loaded = False
        self.allow_fallback: bool = allow_fallback

    def _lazy_load(self):
        """تحميل كسول لـ AuditReleaseAgent من Backbone."""
        if self._loaded:
            return
        try:
            from (
                azmy.backbone_real.agents.specialists.audit_release_agent
            ) import (
                AuditReleaseAgent,
            )

            self._agent = AuditReleaseAgent()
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

    def process(
        self, request: str | dict[str, Any], task: str = "audit"
    ) -> dict[str, Any]:
        """
        معالجة طلب تدقيق — واجهة موحدة مع AZMY.

        Args:
            request: مسار المشروع أو وصف التدقيق
            task: المهمة (audit, scan, gate)

        Returns:
            Dict مع نتائج التدقيق + backbone_linked
        """
        self._lazy_load()

        if self._agent and hasattr(self._agent, "run"):
            try:
                # توحيد run() → process()
                result = self._agent.run(request)

                # تحويل AuditReport إلى Dict
                if hasattr(result, "__dict__"):
                    result_dict = result.__dict__
                else:
                    result_dict = {"report": str(result)}

                result_dict["backbone_linked"] = True
                return result_dict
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
            "description": "تدقيق إطلاق (fallback)",
            "task": task,
            "backbone_linked": False,
        }
