"""Lazy public signing API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "sign_code": "azmy.backbone_real.signing.code_signer",
    "verify_code": "azmy.backbone_real.signing.code_verifier",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
