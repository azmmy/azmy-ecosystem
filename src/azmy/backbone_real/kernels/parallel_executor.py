"""Controlled parallel task executor with kernel and agent isolation."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from dataclasses import dataclass, field
import time
from typing import Any

from .base import IsolationError
from .behavior_monitor import AgentBehaviorMonitor
from .flow_tracer import FlowTracer
from .pipes import AgentPipeManager


def _normalize_kernel(kernel: Any) -> str:
    value = getattr(kernel, "value", kernel)
    norm = str(value).strip()
    if not norm:
        raise IsolationError("Kernel identifier must be a non-empty string.")
    return norm


@dataclass
class ParallelTaskSpec:
    """تعريف مهمة واحدة للتنفيذ المتوازي المعزول."""

    task_id: str
    agent_id: str
    kernel: Any
    fn: Callable[[], Any]
    allowed_kernels: frozenset[str] | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ParallelTaskResult:
    """نتيجة تنفيذ مهمة ضمن دفعة متوازية."""

    task_id: str
    agent_id: str
    kernel: str
    status: str
    value: Any = None
    error: str | None = None
    duration_ms: float = 0.0


class ParallelExecutor:
    """منفّذ متوازي منضبط يفرض العزل ويراقب السلوك ويتتبع التدفق."""

    def __init__(
        self,
        *,
        max_workers: int = 4,
        default_timeout_seconds: float | None = None,
        pipe_manager: AgentPipeManager | None = None,
        behavior_monitor: AgentBehaviorMonitor | None = None,
        flow_tracer: FlowTracer | None = None,
        fail_fast_isolation: bool = True,
    ) -> None:
        if max_workers <= 0:
            raise ValueError("max_workers must be greater than 0")
        if default_timeout_seconds is not None and default_timeout_seconds <= 0:
            raise ValueError("default_timeout_seconds must be positive when provided")

        self.max_workers = max_workers
        self.default_timeout_seconds = default_timeout_seconds
        self.pipe_manager = pipe_manager
        self.behavior_monitor = behavior_monitor
        self.flow_tracer = flow_tracer
        self.fail_fast_isolation = fail_fast_isolation

    def _validate_task_isolation(self, spec: ParallelTaskSpec) -> str:
        if not spec.agent_id or not isinstance(spec.agent_id, str) or not spec.agent_id.strip():
            raise IsolationError("Agent identifier is required for parallel task execution.")

        norm_kernel = _normalize_kernel(spec.kernel)

        if spec.allowed_kernels is not None and norm_kernel not in spec.allowed_kernels:
            raise IsolationError(
                f"Kernel '{norm_kernel}' is not in allowed_kernels for task '{spec.task_id}'."
            )

        if self.pipe_manager is not None:
            addons = getattr(self.pipe_manager, "_addons", None)
            if isinstance(addons, dict) and spec.agent_id in addons:
                addon_spec = addons[spec.agent_id]
                addon_kernels = getattr(addon_spec, "allowed_kernels", None)
                if addon_kernels is not None and norm_kernel not in addon_kernels:
                    raise IsolationError(
                        f"Kernel '{norm_kernel}' is not allowed for addon '{spec.agent_id}'."
                    )

        if self.behavior_monitor is not None and self.behavior_monitor.is_quarantined(spec.agent_id):
            raise IsolationError(
                f"Agent '{spec.agent_id}' is quarantined and cannot execute task '{spec.task_id}'."
            )

        return norm_kernel

    def _run_single(self, spec: ParallelTaskSpec) -> ParallelTaskResult:
        norm_kernel = self._validate_task_isolation(spec)
        start = time.perf_counter()
        try:
            result = spec.fn()
        except Exception as exc:
            duration_ms = (time.perf_counter() - start) * 1000.0
            if self.behavior_monitor is not None:
                try:
                    self.behavior_monitor.detect_anomaly(
                        spec.agent_id,
                        action=f"parallel_task:{spec.task_id}",
                        metrics={
                            "error": True,
                            "duration_ms": duration_ms,
                            "error_type": type(exc).__name__,
                        },
                    )
                except IsolationError:
                    pass
            return ParallelTaskResult(
                task_id=spec.task_id,
                agent_id=spec.agent_id,
                kernel=norm_kernel,
                status="error",
                error=str(exc),
                duration_ms=duration_ms,
            )

        duration_ms = (time.perf_counter() - start) * 1000.0
        if self.behavior_monitor is not None:
            self.behavior_monitor.detect_anomaly(
                spec.agent_id,
                action=f"parallel_task:{spec.task_id}",
                metrics={"duration_ms": duration_ms, "error": False},
            )

        return ParallelTaskResult(
            task_id=spec.task_id,
            agent_id=spec.agent_id,
            kernel=norm_kernel,
            status="ok",
            value=result,
            duration_ms=duration_ms,
        )

    def execute_batch(
        self,
        tasks: Iterable[ParallelTaskSpec],
        *,
        timeout_seconds: float | None = None,
    ) -> list[ParallelTaskResult]:
        task_list = list(tasks)
        if not task_list:
            return []

        validated_pairs: list[tuple[ParallelTaskSpec, str]] = []
        for spec in task_list:
            try:
                norm_kernel = self._validate_task_isolation(spec)
                validated_pairs.append((spec, norm_kernel))
            except IsolationError:
                if self.fail_fast_isolation:
                    raise
                validated_pairs.append((spec, str(getattr(spec.kernel, "value", spec.kernel))))

        effective_timeout = (
            self.default_timeout_seconds if timeout_seconds is None else timeout_seconds
        )
        results_by_id: dict[str, ParallelTaskResult] = {}

        with ThreadPoolExecutor(max_workers=self.max_workers) as pool:
            future_map = {}
            for spec, norm_kernel in validated_pairs:
                if not self.fail_fast_isolation and spec.allowed_kernels is not None:
                    if norm_kernel not in spec.allowed_kernels:
                        results_by_id[spec.task_id] = ParallelTaskResult(
                            task_id=spec.task_id,
                            agent_id=spec.agent_id,
                            kernel=norm_kernel,
                            status="isolated_error",
                            error=f"Kernel '{norm_kernel}' is not allowed for task '{spec.task_id}'.",
                        )
                        continue
                future = pool.submit(self._run_single, spec)
                future_map[future] = (spec, norm_kernel)

            for future, (spec, norm_kernel) in future_map.items():
                try:
                    res = future.result(timeout=effective_timeout)
                    results_by_id[spec.task_id] = res
                except FuturesTimeoutError:
                    results_by_id[spec.task_id] = ParallelTaskResult(
                        task_id=spec.task_id,
                        agent_id=spec.agent_id,
                        kernel=norm_kernel,
                        status="timeout",
                        error=f"Task '{spec.task_id}' timed out after {effective_timeout}s.",
                    )
                except IsolationError:
                    if self.fail_fast_isolation:
                        raise
                    results_by_id[spec.task_id] = ParallelTaskResult(
                        task_id=spec.task_id,
                        agent_id=spec.agent_id,
                        kernel=norm_kernel,
                        status="isolated_error",
                        error="Blocked by kernel/agent isolation policy.",
                    )

        return [results_by_id[spec.task_id] for spec in task_list]
