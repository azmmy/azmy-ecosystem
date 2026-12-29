"""Lazy public assets API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "sha256_file": "azmy.backbone_real.assets.usb_loader",
    "verify_asset": "azmy.backbone_real.assets.usb_loader",
    "load_manifest": "azmy.backbone_real.assets.usb_loader",
    "verify_all_assets": "azmy.backbone_real.assets.usb_loader",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
