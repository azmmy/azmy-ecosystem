"""طبقة التكامل الآمن بين SystemManager والمراقبة.

تستخدم نمط Decorator لتغليف الدوال الحساسة دون تعديلها مباشرة.
جميع الدوال here best-effort: لا ترفع استثناءً أبداً.
"""
from __future__ import annotations
import time
import functools
from typing import Any, Callable, Optional

try:
    from .metrics import get_metrics_collector
    from .tracing import get_flow_tracer
    from ..cache import get_cache
    _OBS_OK = True
except Exception:
    _OBS_OK = False


def instrument_specialist_call(func: Callable) -> Callable:
    """Decorator لتسجيل استدعاءات المتخصصين."""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        if not _OBS_OK:
            return func(*args, **kwargs)
        
        start = time.time()
        agent_name = getattr(func, '__name__', 'unknown')
        task_id = kwargs.get('task_id', 'unknown')
        
        try:
            ft = get_flow_tracer()
            with ft.span(task_id, agent_name, func.__name__):
                result = func(*args, **kwargs)
            
            duration_ms = (time.time() - start) * 1000
            mc = get_metrics_collector()
            mc.record_success(agent_name, duration_ms)
            return result
        except Exception as e:
            duration_ms = (time.time() - start) * 1000
            mc = get_metrics_collector()
            mc.record_failure(agent_name, type(e).__name__, duration_ms)
            raise
    
    return wrapper


def semantic_cache_lookup(query: str) -> Optional[Any]:
    """البحث في Semantic Cache (اختياري)."""
    if not _OBS_OK:
        return None
    try:
        cache = get_cache()
        return cache.get(query)
    except Exception:
        return None


def semantic_cache_store(query: str, response: Any) -> None:
    """حفظ في Semantic Cache (اختياري)."""
    if not _OBS_OK:
        return
    try:
        cache = get_cache()
        cache.put(query, response)
    except Exception:
        pass
