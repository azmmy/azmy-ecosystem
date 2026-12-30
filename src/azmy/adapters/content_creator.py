import logging

"""Content Creator Adapter - النسخة المُصححة والموحدة"""

from dataclasses import dataclass
import importlib
from typing import Any


@dataclass
class ScriptResult:
    content: str
    metadata: dict[str, Any]
    success: bool = True

    def render(self) -> str:
        return self.content


class VideoScriptStudioAgent:
    def __init__(self, provider: str = "gemini", api_key: str | None = None):
        self.provider = provider
        self.api_key = api_key

    def process(
        self, topic: str, tone: str = "مهني", duration: str = "60s", **kwargs
    ) -> ScriptResult:
        """الواجهة الرئيسية الموحدة لجميع الوكلاء"""
        if not topic or not isinstance(topic, str):
            raise ValueError("topic يجب أن يكون نصاً غير فارغ")

        script_content = (
            f"🎬 سيناريو: {topic}\n⏱️ المدة: {duration}\n"
            f"🎨 النبرة: {tone}\n\n[محتوى الفيديو هنا...]"
        )

        return ScriptResult(
            content=script_content,
            metadata={"topic": topic, "provider": self.provider},
        )

    def run(self, *args, **kwargs) -> ScriptResult:
        """للحفاظ على التوافق مع الإصدارات القديمة (Deprecated)"""
        import warnings

        warnings.warn(
            "run() deprecated, use process() instead",
            DeprecationWarning,
            stacklevel=2,
        )
        return self.process(*args, **kwargs)



logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class NormalizedScriptContract:
    source_adapter: str
    status: str
    success: bool
    output: str
    metadata: dict[str, Any]
    bridge_status_name: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_adapter": self.source_adapter,
            "status": self.status,
            "success": self.success,
            "output": self.output,
            "metadata": dict(self.metadata),
            "bridge_status": self.bridge_status_name,
        }


def _resolve_optional_bridge_status(success: bool) -> str | None:
    for module_path in (
        "azmy.bridge.contracts",
        "azmy.backbone_real.bridge.contracts",
    ):
        try:
            mod = importlib.import_module(module_path)
        except (
            ImportError,
            AttributeError,
            RuntimeError,
            TypeError,
            ValueError,
            OSError,
        ) as exc:
            logger.debug("Import skipped: %s", exc)
            continue
        bridge_status = getattr(mod, "BridgeStatus", None)
        if bridge_status is not None:
            candidate = "READY" if success else "FAILED"
            member = getattr(bridge_status, candidate, None)
            return (
                getattr(member, "value", None)
                or getattr(member, "name", candidate)
            )
    return None


def normalize_script_result_for_delegation(
    result: Any,
    *,
    source_adapter: str = "content_creator",
    agent_id: str = "video_script_studio",
) -> NormalizedScriptContract:
    if result is None:
        raise ValueError("لا يمكن تطبيع نتيجة فارغة (None)")
    success = bool(getattr(result, "success", False))
    raw_content = getattr(result, "content", "")
    output = raw_content if isinstance(raw_content, str) else str(raw_content)
    raw_metadata = getattr(result, "metadata", {})
    metadata: dict[str, Any] = (
        dict(raw_metadata) if isinstance(raw_metadata, dict) else {}
    )
    metadata.setdefault("agent_id", agent_id)
    metadata.setdefault("contract_version", "1.0")
    return NormalizedScriptContract(
        source_adapter=source_adapter,
        status="completed" if success else "failed",
        success=success,
        output=output,
        metadata=metadata,
        bridge_status_name=_resolve_optional_bridge_status(success),
    )
