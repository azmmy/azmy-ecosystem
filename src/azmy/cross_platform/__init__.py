"""Lazy public cross_platform API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "Message": "azmy.backbone_real.cross_platform.message_broker",
    "MessageBroker": "azmy.backbone_real.cross_platform.message_broker",
    "QueueGateway": "azmy.backbone_real.cross_platform.queue_gateway",
    "RateLimitedSender": "azmy.backbone_real.cross_platform.rate_limited_sender",
    "WebhookGateway": "azmy.backbone_real.cross_platform.webhook_gateway",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
