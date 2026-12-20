from __future__ import annotations

import importlib
import os
import shutil
import subprocess
from typing import Any

from .contracts import BackboneBridge, BridgeStatus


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


def load_backbone_bridge() -> BackboneBridge:
    projects_dir = os.getenv("BACKBONE_PROJECTS_DIR")
    vault_dir = os.getenv("BACKBONE_VAULT_DIR")

    try:
        mod = importlib.import_module("backbone_agents.bridge")
        factory = getattr(mod, "create_bridge", None)
        if callable(factory):
            return factory(projects_dir=projects_dir, vault_dir=vault_dir)
    except Exception:
        pass

    cli_bin = shutil.which("backbone")
    if cli_bin:
        return CliBackboneBridge(
            binary=cli_bin, projects_dir=projects_dir, vault_dir=vault_dir
        )

    return FallbackBridge(
        reason="neither backbone_agents.bridge nor backbone CLI available"
    )
