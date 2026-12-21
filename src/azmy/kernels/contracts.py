from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(frozen=True)
class KernelStatusView:
    ok: bool
    kernel_name: str
    state: dict[str, Any]
    error: str | None = None


@dataclass(frozen=True)
class KernelExecutionView:
    ok: bool
    output: Any = None
    error: str | None = None


class KernelBridge(Protocol):
    def audit_status(self) -> KernelStatusView: ...
    def brain_status(self) -> KernelStatusView: ...
    def inspect_text(self, text: str) -> KernelExecutionView: ...
