"""Lazy public negotiation API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "Bid": "azmy.backbone_real.negotiation.contract_net",
    "ContractNetManager": "azmy.backbone_real.negotiation.contract_net",
    "MessageType": "azmy.backbone_real.negotiation.message_schema",
    "NegotiationMessage": "azmy.backbone_real.negotiation.message_schema",
    "NegotiationResult": "azmy.backbone_real.negotiation.message_schema",
    "ReplayAttackError": "azmy.backbone_real.negotiation.secure_bus",
    "AgentRegistration": "azmy.backbone_real.negotiation.secure_bus",
    "SecureNegotiationBus": "azmy.backbone_real.negotiation.secure_bus",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
