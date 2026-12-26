"""الجدولة — استيقاظ تلقائي لفحص النظام."""
from __future__ import annotations

from importlib import import_module as _import_module

_LAZY_EXPORTS: dict[str, tuple[str, str]] = {
    "ScheduleEntry": (".schema", "ScheduleEntry"),
    "ScheduleType": (".schema", "ScheduleType"),
    "ScheduleStore": (".store", "ScheduleStore"),
    "cmd_schedule_set": (".commands", "cmd_schedule_set"),
    "cmd_schedule_list": (".commands", "cmd_schedule_list"),
    "cmd_schedule_remove": (".commands", "cmd_schedule_remove"),
    "register_task": (".executor", "register_task"),
    "run_due": (".executor", "run_due"),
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
