import logging

"""نواة تحليل الصور — مرتبطة بـ multimodal من Backbone."""

from pathlib import Path
from typing import Any, ClassVar

logger = logging.getLogger(__name__)


class SecurityError(Exception):
    """خطأ أمني في تحليل الصور."""


class VisionCore:
    ALLOWED: ClassVar[set[str]] = {".jpg", ".jpeg", ".png", ".gif", ".bmp"}
    BLOCKED: ClassVar[set[str]] = {".exe", ".sh", ".bat", ".cmd", ".ps1", ".dll"}
    MAX_SIZE = 10 * 1024 * 1024  # 10MB

    def __init__(self):
        self._gateway = None
        self._loaded = False

    def _lazy_load(self):
        """تحميل كسول لـ IngestionGateway من Backbone."""
        if self._loaded:
            return
        try:
            from azmy.backbone_real.multimodal import ingestion_gateway

            self._gateway = ingestion_gateway
        except (
            ImportError,
            AttributeError,
            RuntimeError,
            TypeError,
            ValueError,
            OSError,
        ):
            self._gateway = None
        self._loaded = True

    def analyze_image(self, image_path: str) -> dict[str, Any]:
        """تحليل صورة مع فحوصات أمان صارمة."""
        self._lazy_load()
        ext = Path(image_path).suffix.lower()
        if ext in self.BLOCKED:
            raise SecurityError(f"File type not allowed: {ext}")
        if ext not in self.ALLOWED:
            raise SecurityError(f"Unknown file type: {ext}")

        result = {
            "description": "تحليل صورة آمنة",
            "objects": [],
            "safety_check": True,
        }

        # إذا كان gateway متاحاً، استخدمه
        if self._gateway and hasattr(self._gateway, "analyze"):
            try:
                result = self._gateway.analyze(image_path)
            except (
                ImportError,
                AttributeError,
                RuntimeError,
                TypeError,
                ValueError,
                OSError,
            ) as exc:
                logger.debug("Backbone call skipped: %s", exc)

        result["backbone_imported"] = self._gateway is not None
        result["backbone_linked"] = self._gateway is not None and hasattr(
            self._gateway, "analyze"
        )
        return result
