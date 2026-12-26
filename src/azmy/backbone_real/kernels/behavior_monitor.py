from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .base import IsolationError
from .pipes import AgentPipeManager


@dataclass
class AnomalyRecord:
    """سجل حالة شذوذ مكتشفة لسلوك وكيل أو ملحق."""

    agent_id: str
    action: str
    reason: str
    severity: str
    action_taken: str
    metrics: dict[str, Any] = field(default_factory=dict)


class AgentBehaviorMonitor:
    """مراقب سلوك الوكلاء لكشف الأنماط غير الطبيعية وعزل الوكيل المخالف."""

    def __init__(
        self,
        pipe_manager: AgentPipeManager | None = None,
        max_calls_per_agent: int = 20,
        max_duration_ms: float = 5000.0,
        max_errors_per_agent: int = 3,
    ) -> None:
        self.pipe_manager = pipe_manager
        self.max_calls_per_agent = max_calls_per_agent
        self.max_duration_ms = max_duration_ms
        self.max_errors_per_agent = max_errors_per_agent

        self._call_counts: dict[str, int] = {}
        self._error_counts: dict[str, int] = {}
        self._quarantined_agents: set[str] = set()
        self.anomalies: list[AnomalyRecord] = []

    def is_quarantined(self, agent_id: str) -> bool:
        return agent_id in self._quarantined_agents

    def release_quarantine(self, agent_id: str) -> None:
        self._quarantined_agents.discard(agent_id)
        self._error_counts[agent_id] = 0

    def detect_anomaly(
        self,
        agent_id: str,
        action: str,
        metrics: dict[str, Any] | None = None,
    ) -> AnomalyRecord | None:
        if not agent_id or not isinstance(agent_id, str):
            raise IsolationError("Agent identifier is required for behavior monitoring.")

        stats = dict(metrics or {})
        if agent_id in self._quarantined_agents:
            rec = AnomalyRecord(
                agent_id=agent_id,
                action=action,
                reason="Agent is currently quarantined due to prior anomalous behavior.",
                severity="critical",
                action_taken="blocked",
                metrics=stats,
            )
            self.anomalies.append(rec)
            raise IsolationError(f"Quarantined agent '{agent_id}' blocked on action '{action}'.")

        calls = self._call_counts.get(agent_id, 0) + 1
        self._call_counts[agent_id] = calls

        if stats.get("error"):
            errors = self._error_counts.get(agent_id, 0) + 1
        else:
            errors = self._error_counts.get(agent_id, 0)
        self._error_counts[agent_id] = errors

        duration_ms = float(stats.get("duration_ms", 0.0))

        reason: str | None = None
        severity = "warning"
        action_taken = "alert"

        if errors > self.max_errors_per_agent:
            reason = f"Exceeded maximum error count ({errors} > {self.max_errors_per_agent})."
            severity = "critical"
            action_taken = "quarantined"
            self._quarantined_agents.add(agent_id)
        elif duration_ms > self.max_duration_ms:
            reason = f"Execution duration ({duration_ms}ms) exceeded limit ({self.max_duration_ms}ms)."
            severity = "high"
            action_taken = "quarantined"
            self._quarantined_agents.add(agent_id)
        elif calls > self.max_calls_per_agent:
            reason = f"Call volume ({calls}) exceeded threshold ({self.max_calls_per_agent})."
            severity = "high"
            action_taken = "throttled_and_quarantined"
            self._quarantined_agents.add(agent_id)

        if reason is None:
            return None

        rec = AnomalyRecord(
            agent_id=agent_id,
            action=action,
            reason=reason,
            severity=severity,
            action_taken=action_taken,
            metrics=stats,
        )
        self.anomalies.append(rec)
        raise IsolationError(f"Anomaly detected for '{agent_id}' during '{action}': {reason}")
