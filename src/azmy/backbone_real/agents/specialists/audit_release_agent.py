from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class AuditRequest:
    target_path: str
    junk_suffixes: tuple[str, ...] = (".pyc", ".pyo", ".tmp", ".bak", ".log")
    max_file_bytes: int = 2_000_000
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class AuditFinding:
    code: str
    severity: str
    message: str
    path: str | None = None


@dataclass(frozen=True)
class AuditReport:
    status: str
    decision: str
    scanned_files: int
    total_bytes: int
    findings: tuple[AuditFinding, ...] = field(default_factory=tuple)


class ScanAggregateGatePattern:
    """Reusable Scan -> Aggregate -> Gate execution pattern for local readiness checks."""

    def scan(self, root: Path, junk_suffixes: tuple[str, ...], max_file_bytes: int) -> dict[str, Any]:
        files = [p for p in sorted(root.rglob("*")) if p.is_file()]
        total_bytes = 0
        junk_files: list[str] = []
        oversized_files: list[str] = []

        for f in files:
            size = f.stat().st_size
            total_bytes += size
            if f.name.endswith(junk_suffixes):
                junk_files.append(str(f))
            if size > max_file_bytes:
                oversized_files.append(str(f))

        return {
            "scanned_files": len(files),
            "total_bytes": total_bytes,
            "junk_files": tuple(junk_files),
            "oversized_files": tuple(oversized_files),
        }

    def aggregate(self, raw: dict[str, Any]) -> list[AuditFinding]:
        findings: list[AuditFinding] = []
        if raw["scanned_files"] == 0:
            findings.append(
                AuditFinding(
                    code="EMPTY_TARGET",
                    severity="warning",
                    message="Target directory contains no files to audit.",
                )
            )
        for p in raw["junk_files"]:
            findings.append(
                AuditFinding(
                    code="JUNK_ARTIFACT",
                    severity="warning",
                    message="Temporary or build artifact detected.",
                    path=p,
                )
            )
        for p in raw["oversized_files"]:
            findings.append(
                AuditFinding(
                    code="OVERSIZED_FILE",
                    severity="blocking",
                    message="File exceeds configured byte limit.",
                    path=p,
                )
            )
        return findings

    def gate(self, findings: list[AuditFinding]) -> tuple[str, str]:
        if any(item.severity == "blocking" for item in findings):
            return ("blocked", "HOLD_RELEASE")
        if findings:
            return ("needs_attention", "REVIEW_REQUIRED")
        return ("ready", "APPROVE_RELEASE")


class AuditReleaseAgent:
    """Standalone specialist agent running Scan -> Aggregate -> Gate on a local path."""

    name: str = "audit_release_agent"

    def __init__(self, pattern: ScanAggregateGatePattern | None = None) -> None:
        self.pattern = pattern or ScanAggregateGatePattern()

    def run(self, request: AuditRequest | str) -> AuditReport:
        req = AuditRequest(target_path=request) if isinstance(request, str) else request
        if not req.target_path or not req.target_path.strip():
            raise ValueError("target_path cannot be empty")
        if req.max_file_bytes < 1:
            raise ValueError("max_file_bytes must be at least 1")

        root = Path(req.target_path)
        if not root.exists() or not root.is_dir():
            raise FileNotFoundError(f"Target directory does not exist: {root}")

        raw = self.pattern.scan(root, req.junk_suffixes, req.max_file_bytes)
        findings = self.pattern.aggregate(raw)
        status, decision = self.pattern.gate(findings)

        return AuditReport(
            status=status,
            decision=decision,
            scanned_files=raw["scanned_files"],
            total_bytes=raw["total_bytes"],
            findings=tuple(findings),
        )
