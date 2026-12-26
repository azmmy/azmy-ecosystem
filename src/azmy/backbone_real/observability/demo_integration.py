"""مثال توضيحي لكيفية ربط SystemManager بالمراقبة.

هذا الملف توضيحي فقط — لا يُعدّل system_manager.py مباشرة.
"""
from __future__ import annotations
from typing import Any, Dict

from .integration import (
    instrument_specialist_call,
    semantic_cache_lookup,
    semantic_cache_store,
)


# مثال: وكيل مُغلَّف بـ instrumentation
@instrument_specialist_call
def example_specialist(item: Any, task: str = "analyze", task_id: str = "demo") -> Dict[str, Any]:
    """مثال وكيل مع مراقبة تلقائية."""
    # 1. البحث في Semantic Cache
    cached = semantic_cache_lookup(f"{task}:{str(item)}")
    if cached is not None:
        return {"source": "cache", "result": cached}
    
    # 2. معالجة حقيقية (هنا تضع منطق الوكيل)
    result = {"processed": True, "task": task, "input": item}
    
    # 3. حفظ في Semantic Cache
    semantic_cache_store(f"{task}:{str(item)}", result)
    
    return result


# اختبار المثال
if __name__ == "__main__":
    from .dashboard import DashboardServer
    
    # بدء Dashboard
    server = DashboardServer(port=18080)
    server.start(blocking=False)
    print(f"🖥️ Dashboard started: {server.url}")
    
    # استدعاء الوكيل
    result1 = example_specialist({"data": "test"}, task="analyze", task_id="task-001")
    print(f"✅ Result 1: {result1}")
    
    # استدعاء ثاني (سيُستخدم Cache)
    result2 = example_specialist({"data": "test"}, task="analyze", task_id="task-002")
    print(f"✅ Result 2 (from cache): {result2}")
    
    print(f"\n📊 Dashboard metrics:")
    from .metrics import get_metrics_collector
    print(get_metrics_collector().get_system_summary())
    
    server.stop()
