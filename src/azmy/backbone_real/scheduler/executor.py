"""الجدولة — تنفيذ المهام المستحقة."""
from __future__ import annotations
import logging
try:
    from backbone_agents.paths import get_projects_dir
except ModuleNotFoundError:
    from azmy.backbone_real.paths import get_projects_dir
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)
from .schema import ScheduleEntry
from .store import ScheduleStore


# سجل المهام المتاحة
TASK_REGISTRY: dict[str, callable] = {}


def register_task(name: str, fn: callable) -> None:
    """تسجيل مهمة قابلة للتنفيذ."""
    TASK_REGISTRY[name] = fn


def _register_builtin_tasks(projects_dir: Path | None = None) -> None:
    """تسجيل المهام المدمجة."""
    if "selfcheck" in TASK_REGISTRY:
        return
    from ..self_healing.checker import self_check
    from pathlib import Path
    def _selfcheck(repair: bool = False):
        # يفحص كل المشاريع في backbone-examples
        target_dir = projects_dir or get_projects_dir()
        if not target_dir.is_dir():
            return {"status": "skipped", "reason": "no projects dir"}
        results = []
        failed_projects = []
        for p in sorted(target_dir.iterdir()):
            if p.is_dir():
                try:
                    r = self_check(p.name, projects_dir=target_dir)
                    ok = bool(r.passed)
                    results.append({"project": p.name, "passed": ok})
                    if not ok:
                        failed_projects.append(p.name)
                except Exception as e:
                    logger.warning("selfcheck failed for %s: %s", p.name, e)
                    results.append({"project": p.name, "error": str(e)})
                    failed_projects.append(p.name)

        repairs = []
        if repair and failed_projects:
            from ..self_healing.repairer import self_repair
            for name in failed_projects:
                try:
                    rep = self_repair(name, projects_dir=target_dir, max_retries=2)
                    repairs.append({
                        "project": name,
                        "repaired": rep.repaired,
                        "attempts": rep.attempts,
                        "quarantined": rep.quarantined,
                    })
                except Exception as e:
                    logger.warning("self_repair failed for %s: %s", name, e)
                    repairs.append({"project": name, "error": str(e)})

        return {
            "status": "done",
            "checked": len(results),
            "results": results,
            "repairs": repairs,
        }
    register_task("selfcheck", _selfcheck)


def _is_due(entry: ScheduleEntry, now: datetime) -> bool:
    """هل الجدول مستحق الآن؟"""
    if not entry.enabled:
        return False
    if entry.type.value == "on_boot":
        return not entry.last_run
    if entry.type.value == "interval":
        if not entry.last_run:
            return True
        last = datetime.fromisoformat(entry.last_run)
        return (now - last).total_seconds() >= entry.interval_seconds
    if entry.type.value == "daily":
        if not entry.at:
            return False
        h, m = (int(x) for x in entry.at.split(":"))
        target_today = now.replace(hour=h, minute=m, second=0, microsecond=0)
        if now < target_today:
            return False
        if not entry.last_run:
            return True
        last = datetime.fromisoformat(entry.last_run)
        return last.date() < now.date()
    return False


def run_due(now: datetime | None = None, projects_dir: Path | None = None) -> list[dict]:
    """يُشغّل كل الجداول المستحقة. يُرجع تقريراً."""
    if projects_dir is not None:
        _register_builtin_tasks(projects_dir=projects_dir)
    else:
        _register_builtin_tasks()
    store = ScheduleStore()
    entries = store.load()
    now = now or datetime.now()
    report = []
    for entry in entries:
        if not _is_due(entry, now):
            continue
        task_fn = TASK_REGISTRY.get(entry.task)
        if task_fn is None:
            report.append({
                "id": entry.id, "task": entry.task,
                "status": "unknown_task",
            })
            continue
        try:
            # pass repair flag from entry.extra (if task = selfcheck)
            repair_flag = bool(entry.extra.get("repair", False))
            if entry.task == "selfcheck":
                result = task_fn(repair=repair_flag)
            else:
                result = task_fn()
            entry.last_run = now.isoformat(timespec="seconds")
            entry.next_run = entry.compute_next_run(now=now)
            store.update(entry)
            report.append({
                "id": entry.id, "task": entry.task,
                "status": "ok", "result": result,
            })
        except Exception as e:
            report.append({
                "id": entry.id, "task": entry.task,
                "status": "error", "error": str(e),
            })
    return report
