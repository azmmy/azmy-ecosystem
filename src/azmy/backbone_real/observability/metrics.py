"""جمع المقاسات الحية للوكلاء والمهام."""
from __future__ import annotations
import time
import threading
from dataclasses import dataclass, field
from typing import Dict, Optional, Any
from collections import defaultdict

@dataclass
class AgentMetrics:
    agent_id: str
    tasks_completed: int = 0
    tasks_failed: int = 0
    total_duration_ms: float = 0.0
    last_active: Optional[float] = None
    error_counts: Dict[str, int] = field(default_factory=lambda: defaultdict(int))

    @property
    def avg_duration_ms(self) -> float:
        total = self.tasks_completed + self.tasks_failed
        return self.total_duration_ms / total if total > 0 else 0.0

    @property
    def success_rate(self) -> float:
        total = self.tasks_completed + self.tasks_failed
        return (self.tasks_completed / total * 100) if total > 0 else 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "tasks_completed": self.tasks_completed,
            "tasks_failed": self.tasks_failed,
            "avg_duration_ms": round(self.avg_duration_ms, 2),
            "success_rate": round(self.success_rate, 2),
            "last_active": self.last_active,
            "error_counts": dict(self.error_counts),
        }

class MetricsCollector:
    def __init__(self):
        self._agents: Dict[str, AgentMetrics] = {}
        self._lock = threading.RLock()
        self._start_time = time.time()
        self._global_tasks = 0
        self._global_errors = 0

    def record_success(self, agent_id: str, duration_ms: float) -> None:
        with self._lock:
            metrics = self._get_or_create(agent_id)
            metrics.tasks_completed += 1
            metrics.total_duration_ms += duration_ms
            metrics.last_active = time.time()
            self._global_tasks += 1

    def record_failure(self, agent_id: str, error_type: str, duration_ms: float = 0.0) -> None:
        with self._lock:
            metrics = self._get_or_create(agent_id)
            metrics.tasks_failed += 1
            metrics.error_counts[error_type] += 1
            metrics.total_duration_ms += duration_ms
            metrics.last_active = time.time()
            self._global_tasks += 1
            self._global_errors += 1

    def _get_or_create(self, agent_id: str) -> AgentMetrics:
        if agent_id not in self._agents:
            self._agents[agent_id] = AgentMetrics(agent_id=agent_id)
        return self._agents[agent_id]

    def get_agent_metrics(self, agent_id: str) -> Optional[AgentMetrics]:
        with self._lock:
            return self._agents.get(agent_id)

    def get_all_metrics(self) -> Dict[str, Dict[str, Any]]:
        with self._lock:
            return {k: v.to_dict() for k, v in self._agents.items()}

    def get_system_summary(self) -> Dict[str, Any]:
        with self._lock:
            uptime = time.time() - self._start_time
            active_agents = sum(
                1
                for m in self._agents.values()
                if m.last_active and (time.time() - m.last_active) < 300
            )
            return {
                "uptime_seconds": round(uptime, 2),
                "total_agents": len(self._agents),
                "active_agents": active_agents,
                "total_tasks": self._global_tasks,
                "total_errors": self._global_errors,
                "error_rate": round(
                (self._global_errors / self._global_tasks * 100) if self._global_tasks > 0 else 0.0, 2
            ),
            }

    def reset(self) -> None:
        with self._lock:
            self._agents.clear()
            self._global_tasks = 0
            self._global_errors = 0
            self._start_time = time.time()

_global_collector: Optional[MetricsCollector] = None

def get_metrics_collector() -> MetricsCollector:
    global _global_collector
    if _global_collector is None:
        _global_collector = MetricsCollector()
    return _global_collector
