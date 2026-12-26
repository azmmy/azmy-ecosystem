"""وحدة أتمتة النشر المعزول (Deployment Module)"""
from importlib import import_module as _import_module

_LAZY_EXPORTS = {
    "SystemdServiceGenerator": (".systemd_generator", "SystemdServiceGenerator"),
    "DeploymentConfig": (".systemd_generator", "DeploymentConfig"),
    "SimpleScriptGenerator": (".script_generator", "SimpleScriptGenerator"),
    "SimpleDeploymentConfig": (".script_generator", "SimpleDeploymentConfig"),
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
