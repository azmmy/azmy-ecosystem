"""Core Brain — المخ المدير."""
from importlib import import_module as _import_module

_LAZY_EXPORTS = {
    "CoreState": (".state", "CoreState"),
    "SystemMode": (".state", "SystemMode"),
    "IntentRouter": (".router", "IntentRouter"),
    "Intent": (".router", "Intent"),
    "Brain": (".brain", "Brain"),
    "require_dev_mode": (".runtime_guard", "require_dev_mode"),
    "is_dev_mode": (".runtime_guard", "is_dev_mode"),
    "RUNTIME_MODE": (".runtime_guard", "RUNTIME_MODE"),
    "AsyncLoggerSetup": (".async_logger", "AsyncLoggerSetup"),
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
