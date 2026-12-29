"""Lazy public scheduler API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "cmd_schedule_set": "azmy.backbone_real.scheduler.commands",
    "cmd_schedule_list": "azmy.backbone_real.scheduler.commands",
    "cmd_schedule_remove": "azmy.backbone_real.scheduler.commands",
    "register_task": "azmy.backbone_real.scheduler.executor",
    "run_due": "azmy.backbone_real.scheduler.executor",
    "ScheduleType": "azmy.backbone_real.scheduler.schema",
    "ScheduleEntry": "azmy.backbone_real.scheduler.schema",
    "ScheduleStore": "azmy.backbone_real.scheduler.store",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
