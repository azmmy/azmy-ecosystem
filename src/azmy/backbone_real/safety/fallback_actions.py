"""Fallback Actions — v8.2 (Sovereign Tactical OS).

Executes emergency actions declared in the contract's escalation block.
Example contract:
  "escalation": {
      "fallback_state": "SAFE_MODE",
      "fallback_actions": ["stop_recording", "trigger_alarm"]
  }
"""
from __future__ import annotations
import logging

logger = logging.getLogger(__name__)

ACTIONS = {
    "stop_recording": lambda: logger.warning("[FALLBACK] Stopping recording"),
    "trigger_alarm": lambda: logger.warning("[FALLBACK] Triggering alarm"),
    "safe_mode": lambda: logger.warning("[FALLBACK] Entering SAFE_MODE"),
}


class FallbackHandler:
    """Reads escalation config and executes fallback actions."""

    def __init__(self, contract: dict):
        escalation = contract.get("escalation") or {}
        self.fallback_state = escalation.get("fallback_state", "SAFE_MODE")
        self.actions = escalation.get("fallback_actions") or []

    def execute(self) -> None:
        """Execute all fallback actions in order."""
        logger.critical(f"[FALLBACK] Entering {self.fallback_state}")
        for action_name in self.actions:
            action = ACTIONS.get(action_name)
            if action:
                action()
            else:
                logger.error(f"[FALLBACK] Unknown action: {action_name}")
