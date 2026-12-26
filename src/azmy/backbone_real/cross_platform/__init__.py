"""
Cross-Platform Communication Module - بروتوكول التواصل بين المنصات المعزول
"""
from importlib import import_module as _import_module

__version__ = "1.0.0"

_LAZY_EXPORTS = {
    "MessageBroker": (".message_broker", "MessageBroker"),
    "Message": (".message_broker", "Message"),
    "WebhookGateway": (".webhook_gateway", "WebhookGateway"),
    "QueueGateway": (".queue_gateway", "QueueGateway"),
    "RateLimitedSender": (".rate_limited_sender", "RateLimitedSender"),
}

__all__ = list(_LAZY_EXPORTS.keys())


def __getattr__(name: str):
    target = _LAZY_EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    mod = _import_module(target[0], package=__name__)
    value = getattr(mod, target[1])
    globals()[name] = value
    return value
