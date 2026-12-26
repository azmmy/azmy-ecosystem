"""SecurityScannerAgent — read-only. Never writes. Never deletes. Never chmods."""
from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from . import rules
from .models import Finding, Severity


class SecurityScannerAgent:
    def __init__(self, project_root: Path, *, name: str = "SecurityScannerAgent"):
        self.project_root = Path(project_root).resolve()
        self.name = name

    def scan(self) -> dict[str, Any]:
        if not self.project_root.is_dir():
            raise NotADirectoryError(f"not a directory: {self.project_root}")

        findings: list[Finding] = []
        findings.extend(rules.scan_secrets(self.project_root))
        findings.extend(rules.scan_permissions(self.project_root))
        findings.extend(rules.scan_symlinks(self.project_root))
        findings.extend(rules.scan_gitignore(self.project_root))
        findings.extend(rules.scan_sensitive_files(self.project_root))

        counts = {s.value: 0 for s in Severity}
        for f in findings:
            counts[f.severity.value] += 1

        order = list(Severity)
        worst = max((f.severity for f in findings), key=lambda s: order.index(s), default=Severity.INFO)

        return {
            "scanner": self.name,
            "project_root": str(self.project_root),
            "scanned_at": datetime.now(timezone.utc).isoformat(),
            "summary": {
                "total": len(findings),
                "by_severity": counts,
                "worst_severity": worst.value,
            },
            "findings": [f.as_dict() for f in findings],
        }
