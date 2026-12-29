"""Tests for Phase 3-b lazy Monitor, Scheduler, Performance, and Utils APIs."""

import pytest


def test_monitor_lazy_exports() -> None:
    import azmy.monitor as monitor

    for sym in ("collect", "render_text", "render_json"):
        assert hasattr(monitor, sym)


def test_scheduler_lazy_exports() -> None:
    import azmy.scheduler as scheduler

    for sym in (
        "cmd_schedule_set",
        "cmd_schedule_list",
        "cmd_schedule_remove",
        "register_task",
        "run_due",
        "ScheduleType",
        "ScheduleEntry",
        "ScheduleStore",
    ):
        assert hasattr(scheduler, sym)


def test_performance_lazy_exports() -> None:
    import azmy.performance as performance

    for sym in ("TTLCache", "ObjectPool"):
        assert hasattr(performance, sym)


def test_utils_lazy_exports() -> None:
    import azmy.utils as utils

    for sym in (
        "is_arabic_shaper_ready",
        "shape_for_display",
        "term_print",
        "render_outputs_summary",
    ):
        assert hasattr(utils, sym)


def test_unknown_attr_raises() -> None:
    import azmy.monitor as monitor
    import azmy.performance as performance
    import azmy.scheduler as scheduler
    import azmy.utils as utils

    with pytest.raises(AttributeError):
        _ = monitor.DoesNotExist
    with pytest.raises(AttributeError):
        _ = scheduler.DoesNotExist
    with pytest.raises(AttributeError):
        _ = performance.DoesNotExist
    with pytest.raises(AttributeError):
        _ = utils.DoesNotExist
