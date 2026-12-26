"""
Lightweight Agent State Tracker.
Saves and restores agent context/state between sessions using built-in json and hashlib.
Zero external dependencies. Strictly lazy-loaded.
"""
import json
import hashlib
import time
from pathlib import Path
from typing import Any, Dict, Optional

class StateTracker:
    """Manages persistent state for agents with integrity verification."""
    
    def __init__(self, state_dir: str = ".backbone_state", default_ttl: int = 86400):
        self.state_dir = Path(state_dir)
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.default_ttl = default_ttl

    def _get_state_path(self, agent_id: str) -> Path:
        return self.state_dir / f"{agent_id}_state.json"

    def _generate_signature(self, data: Dict[str, Any]) -> str:
        """Generates a SHA-256 signature for data integrity."""
        data_str = json.dumps(data, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(data_str.encode("utf-8")).hexdigest()

    def save_state(self, agent_id: str, state: Dict[str, Any], ttl: Optional[int] = None) -> bool:
        """Saves agent state with a timestamp and integrity signature."""
        try:
            expires_at = time.time() + (ttl if ttl is not None else self.default_ttl)
            payload = {
                "agent_id": agent_id,
                "expires_at": expires_at,
                "data": state
            }
            payload["signature"] = self._generate_signature(payload["data"])
            
            state_path = self._get_state_path(agent_id)
            state_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            return True
        except (OSError, TypeError) as e:
            print(f"Failed to save state for {agent_id}: {e}")
            return False

    def load_state(self, agent_id: str) -> Optional[Dict[str, Any]]:
        """Loads and verifies agent state. Returns None if expired or tampered."""
        state_path = self._get_state_path(agent_id)
        if not state_path.exists():
            return None
            
        try:
            payload = json.loads(state_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return None
            
        # Check expiration
        if time.time() > payload.get("expires_at", 0):
            state_path.unlink(missing_ok=True) # Clean up expired state
            return None
            
        # Verify integrity
        expected_sig = self._generate_signature(payload["data"])
        if payload.get("signature") != expected_sig:
            print(f"State integrity check failed for {agent_id}. Possible tampering.")
            return None
            
        return payload["data"]

    def clear_state(self, agent_id: str) -> bool:
        """Clears the state for a specific agent."""
        state_path = self._get_state_path(agent_id)
        if state_path.exists():
            state_path.unlink()
            return True
        return False

# Default global state tracker instance
state_tracker = StateTracker()
