"""موزع المهام على الأنوية الخمس (Parallel Physical Execution)."""
from __future__ import annotations

import time
import concurrent.futures
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List

from .integration import build_five_kernels_registry
from .kernels_bridge import KernelsBridge


class TaskType(str, Enum):
    GATEWAY_REQUEST = "gateway_request"
    COMPILATION_PASS = "compilation_pass"
    REGISTRY_OPERATION = "registry_operation"
    RUNTIME_EXECUTION = "runtime_execution"
    TELEMETRY_COLLECTION = "telemetry_collection"


TASK_TO_KERNEL_MAP = {
    TaskType.GATEWAY_REQUEST: "kernel.gateway",
    TaskType.COMPILATION_PASS: "kernel.compiler",
    TaskType.REGISTRY_OPERATION: "kernel.registry",
    TaskType.RUNTIME_EXECUTION: "kernel.runtime",
    TaskType.TELEMETRY_COLLECTION: "kernel.telemetry",
}


@dataclass
class Task:
    task_id: str
    task_type: TaskType
    addon_id: str
    payload: Dict[str, Any]
    priority: int = 0


@dataclass
class TaskResult:
    task_id: str
    kernel_id: str
    success: bool
    result: Any = None
    error: str = None
    duration_ms: float = 0.0


class KernelTaskDispatcher:
    """موزع مهام مع ProcessPoolExecutor للتوازي الحقيقي."""

    def __init__(self) -> None:
        registry = build_five_kernels_registry()
        self._bridge = KernelsBridge(plugins_registry=registry)
        self._registry = registry

    def dispatch(self, task: Task) -> TaskResult:
        kernel_id = TASK_TO_KERNEL_MAP.get(task.task_type)
        if kernel_id is None:
            return TaskResult(
                task_id=task.task_id,
                kernel_id="unknown",
                success=False,
                error=f"Unknown task type: {task.task_type}",
            )

        start = time.time()
        try:
            result, _ = self._bridge.execute_in_plugins(kernel_id, task.addon_id, task.payload)
            return TaskResult(
                task_id=task.task_id,
                kernel_id=kernel_id,
                success=True,
                result=result,
                duration_ms=(time.time() - start) * 1000,
            )
        except Exception as e:
            return TaskResult(
                task_id=task.task_id,
                kernel_id=kernel_id,
                success=False,
                error=str(e),
                duration_ms=(time.time() - start) * 1000,
            )

    def dispatch_batch(self, tasks: List[Task], parallel: bool = True, use_processes: bool = False) -> List[TaskResult]:
        """توزيع مجموعة مهام.

        Args:
            parallel: متوازٍ
            use_processes: ProcessPoolExecutor (عزل حقيقي) أو ThreadPoolExecutor
        """
        if not parallel:
            return [self.dispatch(task) for task in tasks]

        ExecutorClass = (
            concurrent.futures.ProcessPoolExecutor
            if use_processes
            else concurrent.futures.ThreadPoolExecutor
        )
        results = []
        with ExecutorClass(max_workers=5) as executor:
            futures = {executor.submit(self.dispatch, task): task for task in tasks}
            for future in concurrent.futures.as_completed(futures):
                results.append(future.result())
        return results

    def get_kernel_load(self) -> Dict[str, int]:
        load = {}
        for kernel_id in TASK_TO_KERNEL_MAP.values():
            count = sum(1 for key in self._registry._addons.keys() if key[0] == kernel_id)
            load[kernel_id] = count
        return load
