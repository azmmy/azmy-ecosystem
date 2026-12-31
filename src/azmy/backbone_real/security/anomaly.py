from datetime import datetime, timezone
from typing import Any, Dict, List


class AgentBehaviorMonitor:
    def __init__(self, cpu_threshold: float = 85.0, memory_mb_threshold: float = 1024.0) -> None:
        self.cpu_threshold = cpu_threshold
        self.memory_mb_threshold = memory_mb_threshold
        self.history: Dict[str, List[Dict[str, Any]]] = {}

    def detect_anomaly(self, agent_id: str, action: str, metrics: Dict[str, Any] | None = None) -> Dict[str, Any]:
        m = metrics or {}
        cpu = float(m.get("cpu_percent", 0.0))
        mem = float(m.get("memory_mb", 0.0))
        suspicious = bool(m.get("suspicious_action", False))
        reasons: List[str] = []
        if cpu > self.cpu_threshold:
            reasons.append("high_cpu")
        if mem > self.memory_mb_threshold:
            reasons.append("high_memory")
        if suspicious:
            reasons.append("suspicious_behavior")
        if "isolate" in reasons or (cpu > 95.0 and mem > self.memory_mb_threshold):
            decision = "isolate"
        elif suspicious:
            decision = "throttle"
        elif reasons:
            decision = "alert"
        else:
            decision = "normal"
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "agent_id": agent_id,
            "action": action,
            "metrics": m,
            "reasons": reasons,
            "decision": decision,
        }
        self.history.setdefault(agent_id, []).append(record)
        return record
