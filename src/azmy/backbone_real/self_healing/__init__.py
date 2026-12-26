"""Self-Healing package — post-operation self-check and self-repair."""
from __future__ import annotations

from importlib import import_module as _import_module

_LAZY_EXPORTS: dict[str, tuple[str, str | None]] = {
    "self_check": (".checker", "self_check"),
    "SelfCheckResult": (".checker", "SelfCheckResult"),
    "self_repair": (".repairer", "self_repair"),
    "SelfRepairResult": (".repairer", "SelfRepairResult"),
    "self_log": (".logger", "self_log"),
    "HealingDecision": (".agent", "HealingDecision"),
    "SelfHealingAgent": (".agent", "SelfHealingAgent"),
}

__all__ = list(_LAZY_EXPORTS.keys())


def __getattr__(name: str):
    target = _LAZY_EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    mod_name, attr_name = target
    mod = _import_module(mod_name, package=__name__)
    value = mod if attr_name is None else getattr(mod, attr_name)
    globals()[name] = value
    return value
