"""Lazy public deployment API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "SimpleDeploymentConfig": "azmy.backbone_real.deployment.script_generator",
    "SimpleScriptGenerator": "azmy.backbone_real.deployment.script_generator",
    "DeploymentConfig": "azmy.backbone_real.deployment.systemd_generator",
    "SystemdServiceGenerator": "azmy.backbone_real.deployment.systemd_generator",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
