"""Lazy public gateways API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "BaseGateway": "azmy.backbone_real.gateways.base_gateway",
    "DatabaseGateway": "azmy.backbone_real.gateways.database_gateway",
    "GatewayRegistry": "azmy.backbone_real.gateways.gateway_registry",
    "HTTPGateway": "azmy.backbone_real.gateways.http_gateway",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
