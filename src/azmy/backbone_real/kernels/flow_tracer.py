from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

from .base import IsolationError
from .pipes import AgentPipeManager


@dataclass
class TraceSpan:
    """سجل خطوة واحدة ضمن تتبع تنفيذ ملحق معزول."""

    task_id: str
    source_kernel: str
    addon_name: str
    agent_name: str
    status: str
    duration_ms: float
    invocation_id: str | None = None
    error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class FlowTracer:
    """متتبع تدفق المهام المربوط بـ AgentPipeManager."""

    def __init__(self, pipe_manager: AgentPipeManager) -> None:
        self.pipe_manager = pipe_manager
        self._spans_by_task: dict[str, list[TraceSpan]] = {}

    def invoke_and_trace(
        self,
        task_id: str,
        source_kernel: str,
        addon_name: str,
        payload: dict[str, Any] | None = None,
        lazy_import: bool = True,
        metadata: dict[str, Any] | None = None,
    ) -> Any:
        start = time.perf_counter()
        try:
            invocation = self.pipe_manager.invoke(
                source_kernel=source_kernel,
                addon_name=addon_name,
                payload=payload or {},
                lazy_import=lazy_import,
            )
        except IsolationError as exc:
            duration_ms = (time.perf_counter() - start) * 1000.0
            span = TraceSpan(
                task_id=task_id,
                source_kernel=source_kernel,
                addon_name=addon_name,
                agent_name="blocked",
                status="isolated_error",
                duration_ms=duration_ms,
                invocation_id=None,
                error=str(exc),
                metadata=dict(metadata or {}),
            )
            self._spans_by_task.setdefault(task_id, []).append(span)
            raise

        duration_ms = (time.perf_counter() - start) * 1000.0
        span = TraceSpan(
            task_id=task_id,
            source_kernel=invocation.source_kernel,
            addon_name=invocation.target_addon,
            agent_name=invocation.agent_name,
            status=invocation.status,
            duration_ms=duration_ms,
            invocation_id=invocation.invocation_id,
            error=invocation.error,
            metadata=dict(metadata or {}),
        )
        self._spans_by_task.setdefault(task_id, []).append(span)
        return invocation

    def trace_task(self, task_id: str) -> dict[str, Any]:
        spans = list(self._spans_by_task.get(task_id, []))
        total_duration_ms = sum(s.duration_ms for s in spans)
        success = bool(spans) and all(s.status in {"ok", "completed", "success"} for s in spans)
        return {
            "task_id": task_id,
            "timeline": [
                {
                    "source_kernel": s.source_kernel,
                    "addon_name": s.addon_name,
                    "agent_name": s.agent_name,
                    "invocation_id": s.invocation_id,
                    "status": s.status,
                    "duration_ms": round(s.duration_ms, 4),
                    "error": s.error,
                    "metadata": s.metadata,
                }
                for s in spans
            ],
            "total_duration_ms": round(total_duration_ms, 4),
            "success": success,
        }
