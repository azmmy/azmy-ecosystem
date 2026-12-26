from datetime import datetime, timezone
from typing import Any, Dict, List


class DynamicPermissionSystem:
    def __init__(self, high_risk_actions: List[str] | None = None) -> None:
        self.high_risk = set(high_risk_actions or ["delete_data", "modify_permissions", "external_network"])
        self.learned_allow: Dict[str, set[str]] = {}
        self.audit_log: List[Dict[str, Any]] = []

    def request_permission(self, agent_id: str, action: str, context: Dict[str, Any] | None = None) -> str:
        ctx = context or {}
        allowed_set = self.learned_allow.setdefault(agent_id, set())
        if ctx.get("explicit_deny"):
            decision = "deny"
        elif action in allowed_set:
            decision = "allow"
        elif action in self.high_risk or ctx.get("high_risk"):
            decision = "human_approval"
        else:
            allowed_set.add(action)
            decision = "allow"
        self.audit_log.append({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "agent_id": agent_id,
            "action": action,
            "decision": decision,
            "context": ctx,
        })
        return decision

    def audit_trail(self) -> List[Dict[str, Any]]:
        return list(self.audit_log)
