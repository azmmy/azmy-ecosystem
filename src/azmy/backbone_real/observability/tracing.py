"""تتبع تدفق المهام عبر الوكلاء (Flow Tracing)."""
from __future__ import annotations
import time
import uuid
import threading
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from contextlib import contextmanager

@dataclass
class TraceSpan:
    span_id: str
    task_id: str
    agent_id: str
    action: str
    start_time: float
    end_time: Optional[float] = None
    status: str = "running"
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def duration_ms(self) -> float:
        if self.end_time is None:
            return 0.0
        return (self.end_time - self.start_time) * 1000

    def finish(self, status: str = "success", error: Optional[str] = None) -> None:
        self.end_time = time.time()
        self.status = status
        self.error = error

    def to_dict(self) -> Dict[str, Any]:
        return {
            "span_id": self.span_id, "task_id": self.task_id, "agent_id": self.agent_id,
            "action": self.action, "start_time": self.start_time, "end_time": self.end_time,
            "duration_ms": round(self.duration_ms, 2), "status": self.status,
            "error": self.error, "metadata": self.metadata,
        }

@dataclass
class TaskTrace:
    task_id: str
    started_at: float
    spans: List[TraceSpan] = field(default_factory=list)
    status: str = "running"

    @property
    def total_duration_ms(self) -> float:
        return sum(s.duration_ms for s in self.spans) if self.spans else 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "started_at": self.started_at,
            "total_duration_ms": round(self.total_duration_ms, 2),
            "status": self.status,
            "spans": [s.to_dict() for s in self.spans],
        }

class FlowTracer:
    def __init__(self, max_traces: int = 10000):
        self._traces: Dict[str, TaskTrace] = {}
        self._lock = threading.RLock()
        self._max_traces = max_traces

    def start_task(self, task_id: Optional[str] = None) -> str:
        task_id = task_id or str(uuid.uuid4())
        with self._lock:
            self._traces[task_id] = TaskTrace(task_id=task_id, started_at=time.time())
            self._enforce_limit()
        return task_id

    def _enforce_limit(self) -> None:
        if len(self._traces) > self._max_traces:
            sorted_traces = sorted(self._traces.items(), key=lambda x: x[1].started_at)
            for task_id, _ in sorted_traces[:len(sorted_traces)//10]:
                del self._traces[task_id]

    @contextmanager
    def span(self, task_id: str, agent_id: str, action: str, **metadata):
        span = TraceSpan(
            span_id=str(uuid.uuid4()),
            task_id=task_id,
            agent_id=agent_id,
            action=action,
            start_time=time.time(),
            metadata=metadata,
        )
        with self._lock:
            # إنشاء trace تلقائياً إذا لم يكن موجوداً
            if task_id not in self._traces:
                self._traces[task_id] = TaskTrace(task_id=task_id, started_at=time.time())
            self._traces[task_id].spans.append(span)
        try:
            yield span
            span.finish(status="success")
        except Exception as e:
            span.finish(status="failed", error=str(e))
            raise
        finally:
            with self._lock:
                if task_id in self._traces:
                    self._traces[task_id].status = "completed"

    def get_trace(self, task_id: str) -> Optional[TaskTrace]:
        with self._lock:
            return self._traces.get(task_id)

    def get_all_traces(self, limit: int = 100) -> List[Dict[str, Any]]:
        with self._lock:
            traces = sorted(self._traces.values(), key=lambda t: t.started_at, reverse=True)[:limit]
            return [t.to_dict() for t in traces]

_global_tracer: Optional[FlowTracer] = None
def get_flow_tracer() -> FlowTracer:
    global _global_tracer
    if _global_tracer is None:
        _global_tracer = FlowTracer()
    return _global_tracer
