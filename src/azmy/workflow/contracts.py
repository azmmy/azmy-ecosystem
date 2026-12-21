from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(frozen=True)
class SecretFindingView:
    rule_id: str
    line_number: int
    severity: str
    summary: str


@dataclass(frozen=True)
class WorkflowScanReport:
    ok: bool
    findings: list[SecretFindingView]
    raw_report: dict[str, Any] | None = None
    error: str | None = None


@dataclass(frozen=True)
class RefineResult:
    ok: bool
    refined_code: str | None = None
    error: str | None = None


class WorkflowEngineAdapter(Protocol):
    def scan_secrets(
        self, content: str, source: str = "<memory>"
    ) -> WorkflowScanReport: ...
    def refine_code(self, code: str, language: str = "python") -> RefineResult: ...
