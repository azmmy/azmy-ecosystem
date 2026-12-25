from __future__ import annotations

import importlib
import os
import shutil
import subprocess
from typing import Any

from .capabilities import detect_capabilities
from .contracts import BackboneBridge, BridgeStatus


class BridgeUnavailableError(RuntimeError):
    """Raised when no real Backbone bridge is available and fallback is disabled."""


class FallbackBridge:
    def __init__(self, reason: str = "backbone package not installed") -> None:
        self._reason = reason

    def status(self) -> BridgeStatus:
        return BridgeStatus(
            available=False,
            mode="fallback",
            projects_dir=os.getenv("BACKBONE_PROJECTS_DIR"),
            vault_dir=os.getenv("BACKBONE_VAULT_DIR"),
            reason=self._reason,
        )

    def run_contract(self, contract: dict[str, Any]) -> dict[str, Any]:
        return {
            "ok": False,
            "mode": "fallback",
            "contract_id": contract.get("id", "unknown"),
            "error": self._reason,
            "output": None,
        }


class CliBackboneBridge:
    """Thin read-only/status adapter over installed `backbone` CLI without sys.path hacks."""

    def __init__(
        self, binary: str, projects_dir: str | None, vault_dir: str | None
    ) -> None:
        self._binary = binary
        self._projects_dir = projects_dir
        self._vault_dir = vault_dir

    def status(self) -> BridgeStatus:
        return BridgeStatus(
            available=True,
            mode="backbone_cli",
            projects_dir=self._projects_dir,
            vault_dir=self._vault_dir,
            reason=None,
        )

    def run_contract(self, contract: dict[str, Any]) -> dict[str, Any]:
        action = contract.get("action", "status")
        if action not in {"status", "selfcheck"}:
            return {
                "ok": False,
                "mode": "backbone_cli",
                "contract_id": contract.get("id", "unknown"),
                "error": f"unsupported action: {action}",
            }
        proc = subprocess.run(
            [self._binary, action],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        return {
            "ok": proc.returncode == 0,
            "mode": "backbone_cli",
            "contract_id": contract.get("id", "unknown"),
            "returncode": proc.returncode,
            "stdout": proc.stdout.strip(),
            "stderr": proc.stderr.strip(),
        }


class LocalBackboneBridge:
    """Bridge to a local/symlinked Backbone package — real capability detection."""

    def status(self) -> BridgeStatus:
        caps = detect_capabilities()
        return BridgeStatus(
            available=caps.found,
            mode="backbone_local",
            projects_dir=caps.root,
            vault_dir=None,
            reason=None if caps.found else "backbone package not found",
        )

    def run_contract(self, contract: dict[str, Any]) -> dict[str, Any]:
        action = contract.get("action", "status")
        cid = contract.get("id", "unknown")
        if action in {"status", "capabilities", "list_capabilities"}:
            caps = detect_capabilities()
            return {
                "ok": caps.found,
                "mode": "backbone_local",
                "contract_id": cid,
                "capabilities": caps.to_dict(),
            }
        return {
            "ok": False,
            "mode": "backbone_local",
            "contract_id": cid,
            "error": f"unsupported action: {action}",
        }


def load_backbone_bridge(allow_fallback: bool = True) -> BackboneBridge:
    projects_dir = os.getenv("BACKBONE_PROJECTS_DIR")
    vault_dir = os.getenv("BACKBONE_VAULT_DIR")

    if detect_capabilities().found:
        return LocalBackboneBridge()

    try:
        mod = importlib.import_module("backbone_agents.bridge")
        factory = getattr(mod, "create_bridge", None)
        if callable(factory):
            return factory(projects_dir=projects_dir, vault_dir=vault_dir)
    except (ImportError, TypeError, AttributeError, OSError):
        pass

    cli_bin = shutil.which("backbone")
    if cli_bin:
        return CliBackboneBridge(
            binary=cli_bin, projects_dir=projects_dir, vault_dir=vault_dir
        )

    reason = "neither backbone package nor CLI available"
    if not allow_fallback:
        raise BridgeUnavailableError(reason)
    return FallbackBridge(reason=reason)
