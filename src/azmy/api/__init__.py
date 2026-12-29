"""Lazy public API gateway exports delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "APIGateway": "azmy.backbone_real.api.gateway",
    "TokenStore": "azmy.backbone_real.api.auth",
    "RateLimiter": "azmy.backbone_real.api.auth",
    "get_token_store": "azmy.backbone_real.api.auth",
    "get_rate_limiter": "azmy.backbone_real.api.auth",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
