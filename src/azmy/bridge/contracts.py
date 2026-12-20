from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(frozen=True)
class BridgeStatus:
    available: bool
    mode: str  # "backbone_local" | "backbone_cli" | "fallback"
    projects_dir: str | None
    vault_dir: str | None
    reason: str | None = None


class BackboneBridge(Protocol):
    def status(self) -> BridgeStatus: ...
    def run_contract(self, contract: dict[str, Any]) -> dict[str, Any]: ...
