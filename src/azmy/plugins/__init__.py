"""Lazy public plugins API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "KernelCapability": "azmy.backbone_real.plugins.capabilities",
    "CapabilityViolationError": "azmy.backbone_real.plugins.capabilities",
    "KernelPermissionPolicy": "azmy.backbone_real.plugins.capabilities",
    "CapabilityVerifier": "azmy.backbone_real.plugins.capabilities",
    "PluginManager": "azmy.backbone_real.plugins.manager",
    "AddonManifest": "azmy.backbone_real.plugins.registry",
    "RegisteredAddon": "azmy.backbone_real.plugins.registry",
    "AddonRegistry": "azmy.backbone_real.plugins.registry",
    "KernelsBridge": "azmy.backbone_real.plugins.kernels_bridge",
    "UnifiedGateway": "azmy.backbone_real.plugins.kernels_bridge",
    "create_unified_system": "azmy.backbone_real.plugins.kernels_bridge",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
