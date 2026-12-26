"""Core Brain — المحرك المركزي."""
from __future__ import annotations

import asyncio
import inspect
from dataclasses import dataclass, field
from typing import Any, Callable

from .router import Intent, IntentRouter
from .split_brain import (
    AttachmentRequest,
    AttachmentResponse,
    CallbackRegistry,
    PipeEndpoint,
)
from .state import CoreState, SystemMode


@dataclass
class BrainResult:
    """نتيجة تشغيل المخ."""

    intent: Intent
    dispatched: bool
    handler: str = ""
    result: Any = None
    error: str = ""


class Brain:
    """المخ المركزي — يستقبل النية، يوجهها، يُنفّذها، ويتواصل مع الملحقات المعزولة."""

    def __init__(
        self,
        state: CoreState | None = None,
        pipe: PipeEndpoint | None = None,
        registry: CallbackRegistry | None = None,
    ):
        self.state = state or CoreState()
        self.router = IntentRouter()
        self.handlers: dict[str, Callable] = {}
        self.pipe = pipe or PipeEndpoint(registry or CallbackRegistry())

    def register_handler(self, category: str, fn: Callable) -> None:
        """تسجيل معالج لفئة (vision, pdf, lint, ...)."""
        self.handlers[category] = fn

    def register_attachment(
        self,
        capability: str,
        callback: Callable[[AttachmentRequest], AttachmentResponse],
    ) -> None:
        """تسجيل قدرة ملحق معزول عبر سجل الاستدعاءات."""
        self.pipe.registry.register(capability, callback)

    def request_attachment(
        self,
        capability: str,
        payload: dict[str, Any] | None = None,
    ) -> AttachmentResponse:
        """إرسال طلب ملحق عبر نقطة النقل الأنبوبية."""
        req = AttachmentRequest(capability=capability, payload=payload or {})
        return self.pipe.send(req)

    async def process(self, text: str) -> BrainResult:
        """استقبال نص حر → intent → handler أو attachment → نتيجة."""
        intent = self.router.route(text)

        await self.state.transition_to(SystemMode.ACTIVE)
        await self.state.record({"event": "intent", "category": intent.category, "text": text})

        try:
            if intent.category == "unknown":
                return BrainResult(
                    intent=intent,
                    dispatched=False,
                    error="نية غير مفهومة — جرّب صياغة أوضح",
                )

            handler = self.handlers.get(intent.category)
            if handler is None and self.pipe.registry.has_capability(intent.category):
                att_res = self.request_attachment(
                    intent.category,
                    {"text": text, "category": intent.category},
                )
                if not att_res.ok:
                    return BrainResult(
                        intent=intent,
                        dispatched=False,
                        handler=f"attachment:{intent.category}",
                        error=att_res.error or "فشل تنفيذ الملحق",
                    )
                await self.state.record({
                    "event": "attachment_dispatch",
                    "category": intent.category,
                    "result_type": type(att_res.data).__name__,
                })
                return BrainResult(
                    intent=intent,
                    dispatched=True,
                    handler=f"attachment:{intent.category}",
                    result=att_res.data,
                )

            if handler is None:
                return BrainResult(
                    intent=intent,
                    dispatched=False,
                    error=f"لا معالج مسجل للفئة: {intent.category}",
                )

            await self.state.register_task(f"intent:{intent.category}", intent)
            try:
                if inspect.iscoroutinefunction(handler):
                    result = await handler(intent)
                else:
                    result = handler(intent)
            finally:
                await self.state.unregister_task(f"intent:{intent.category}")

            await self.state.record({
                "event": "dispatch",
                "category": intent.category,
                "result_type": type(result).__name__,
            })
            return BrainResult(
                intent=intent,
                dispatched=True,
                handler=intent.category,
                result=result,
            )
        except Exception as exc:
            await self.state.record({"event": "error", "error": str(exc)})
            return BrainResult(
                intent=intent,
                dispatched=False,
                error=f"خطأ في التنفيذ: {exc}",
            )
        finally:
            await self.state.transition_to(SystemMode.IDLE)

    def run(self, text: str) -> BrainResult:
        """نسخة متزامنة — للاستخدام من CLI."""
        return asyncio.run(self.process(text))
