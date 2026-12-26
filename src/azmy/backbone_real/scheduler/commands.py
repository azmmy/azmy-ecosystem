"""الجدولة — أوامر CLI."""
from __future__ import annotations
import sys
from datetime import datetime
from .schema import ScheduleEntry, ScheduleType
from .store import ScheduleStore


def _now_id() -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def cmd_schedule_set(args) -> int:
    """إضافة جدول جديد."""
    store = ScheduleStore()
    schedule_type = getattr(args, "type", "daily")

    if schedule_type == "daily":
        at = getattr(args, "at", None)
        if not at:
            print("خطأ: --at مطلوب للجدول اليومي (مثال: --at 02:00)", file=sys.stderr)
            return 1
        entry = ScheduleEntry(
            id=_now_id(), task=args.task, type=ScheduleType.DAILY, at=at,
        )
    elif schedule_type == "interval":
        secs = getattr(args, "interval_seconds", None)
        if not secs or secs <= 0:
            print("خطأ: --interval-seconds مطلوب (> 0)", file=sys.stderr)
            return 1
        entry = ScheduleEntry(
            id=_now_id(), task=args.task,
            type=ScheduleType.INTERVAL, interval_seconds=secs,
        )
    elif schedule_type == "on_boot":
        entry = ScheduleEntry(
            id=_now_id(), task=args.task, type=ScheduleType.ON_BOOT,
        )
    else:
        print(f"خطأ: نوع غير معروف: {schedule_type}", file=sys.stderr)
        return 1

    try:
        store.add(entry)
    except ValueError as exc:
        print(f"خطأ: {exc}", file=sys.stderr)
        return 1

    print(f"✓ تم. الجدولة: {entry.id}")
    print(f"  المهمة: {entry.task}")
    print(f"  النوع: {entry.type.value}")
    if entry.at:
        print(f"  الوقت: {entry.at}")
    if entry.interval_seconds:
        print(f"  كل: {entry.interval_seconds} ثانية")
    return 0


def cmd_schedule_list(args) -> int:
    """عرض كل الجداول."""
    entries = ScheduleStore().load()
    if not entries:
        print("لا توجد جداول.")
        return 0
    print(f"{'ID':<20} | {'المهمة':<15} | {'النوع':<10} | {'التفصيل':<15} | {'الحالة'}")
    print("-" * 80)
    for e in entries:
        detail = e.at if e.at else (
            f"كل {e.interval_seconds}s" if e.interval_seconds else "—"
        )
        status = "✓" if e.enabled else "✗"
        print(f"{e.id:<20} | {e.task:<15} | {e.type.value:<10} | {detail:<15} | {status}")
    print(f"\nالإجمالي: {len(entries)} جدولاً.")
    return 0


def cmd_schedule_remove(args) -> int:
    """حذف جدول."""
    store = ScheduleStore()
    if store.remove(args.entry_id):
        print(f"✓ حُذف: {args.entry_id}")
        return 0
    print(f"✗ لا يوجد: {args.entry_id}", file=sys.stderr)
    return 1
