"""وحدة التفاوض الآمن (Secure Negotiation Module)"""
from importlib import import_module as _import_module

_LAZY_EXPORTS = {
    "NegotiationMessage": (".message_schema", "NegotiationMessage"),
    "NegotiationResult": (".message_schema", "NegotiationResult"),
    "MessageType": (".message_schema", "MessageType"),
    "SecureNegotiationBus": (".secure_bus", "SecureNegotiationBus"),
    "AgentRegistration": (".secure_bus", "AgentRegistration"),
    "ContractNetManager": (".contract_net", "ContractNetManager"),
    "Bid": (".contract_net", "Bid"),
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
