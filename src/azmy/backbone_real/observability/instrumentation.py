"""طبقة الربط الآمن بين SystemManager ونظام المراقبة.

كل الدوال هنا best-effort: لا ترفع استثناءً أبداً، حتى لو فشل
الاستيراد أو التسجيل، لأن المراقبة يجب ألا تُعطّل تنفيذ المهام.
"""
from __future__ import annotations
import time
from typing import Optional, Any
from contextlib import contextmanager

try:
    from .metrics import get_metrics_collector
    from .tracing import get_flow_tracer
    _OBS_OK = True
except Exception:  # pragma: no cover
    _OBS_OK = False


def record_specialist_call(
    agent_name: str,
    status: str,
    duration_ms: float,
    error_type: Optional[str] = None,
) -> None:
    """تسجيل نتيجة استدعاء متخصص في الـ Dashboard."""
    if not _OBS_OK:
        return
    try:
        mc = get_metrics_collector()
        if status == "completed":
            mc.record_success(agent_name, duration_ms)
        else:
            mc.record_failure(agent_name, error_type or status, duration_ms)
    except Exception:
        pass  # المراقبة لا تُعطّل العمل


@contextmanager
def trace_specialist(task_id: str, agent_name: str, action: str):
    """فتح span تتبع حول تنفيذ متخصص (اختياري، آمن)."""
    if not _OBS_OK:
        yield
        return
    try:
        ft = get_flow_tracer()
        with ft.span(task_id, agent_name, action):
            yield
    except Exception:
        yield  # لا نبتلع الاستثناء الأصلي للمهمة


def start_dashboard(port: int = 8080) -> Optional[Any]:
    """تشغيل لوحة التحكم في خلفية آمنة (daemon)."""
    if not _OBS_OK:
        return None
    try:
        from .dashboard import DashboardServer
        server = DashboardServer(port=port)
        server.start(blocking=False)
        return server
    except Exception:
        return None
