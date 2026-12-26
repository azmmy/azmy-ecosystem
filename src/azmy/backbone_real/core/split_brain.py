"""Split-Brain Protocol & Transport — عقل منفصل وملحقات عبر رسائل واستدعاءات."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable
import uuid


@dataclass
class AttachmentRequest:
    """طلب ملحق أو قدرة غير متوفرة مباشرة في العقل."""
    capability: str
    payload: dict[str, Any] = field(default_factory=dict)
    request_id: str = field(default_factory=lambda: str(uuid.uuid4()))


@dataclass
class AttachmentResponse:
    """استجابة الملحق لطلب العقل."""
    request_id: str
    ok: bool
    data: Any = None
    error: str = ""


class CallbackRegistry:
    """سجل ربط القدرات بمعالجات الملحقات."""

    def __init__(self) -> None:
        self._callbacks: dict[str, Callable[[AttachmentRequest], AttachmentResponse]] = {}

    def register(
        self,
        capability: str,
        callback: Callable[[AttachmentRequest], AttachmentResponse],
    ) -> None:
        self._callbacks[capability] = callback

    def resolve(self, capability: str) -> Callable[[AttachmentRequest], AttachmentResponse] | None:
        return self._callbacks.get(capability)

    def has_capability(self, capability: str) -> bool:
        return capability in self._callbacks


class PipeEndpoint:
    """نقطة نقل رسائل بين العقل والملحقات."""

    def __init__(self, registry: CallbackRegistry | None = None) -> None:
        self.registry = registry or CallbackRegistry()

    def send(self, request: AttachmentRequest) -> AttachmentResponse:
        handler = self.registry.resolve(request.capability)
        if handler is None:
            return AttachmentResponse(
                request_id=request.request_id,
                ok=False,
                error=f"No attachment registered for capability: {request.capability}",
            )
        return handler(request)
