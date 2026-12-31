"""أنبوب فحص الأنواع — عزل mypy عن العقل."""
from __future__ import annotations
import subprocess
import sys
import time
import re
from dataclasses import dataclass
from pathlib import Path
from .base import BasePipeline

@dataclass
class TypeCheckReport:
    """تقرير نتائج فحص الأنواع."""
    errors: int = 0
    files_checked: int = 0
    duration_seconds: float = 0.0
    stdout: str = ""
    stderr: str = ""
    status: str = "ok"  # ok, timeout, error, tool_missing

    __test__ = False

    @property
    def is_success(self) -> bool:
        return self.status == "ok" and self.errors == 0

class TypeCheckPipeline(BasePipeline):
    """تنفيذ فحص الأنواع في عملية فرعية معزولة."""
    __test__ = False

    @classmethod
    def run(cls, target_path: Path | str, timeout: int = 30) -> TypeCheckReport:
        target = Path(target_path)
        if not target.exists():
            return TypeCheckReport(status="error", stderr=f"Path not found: {target}")

        start = time.time()
        try:
            proc = subprocess.run(
                [sys.executable, "-m", "mypy", str(target), "--no-error-summary"],
                capture_output=True, text=True, timeout=timeout,
                cwd=str(target.parent if target.is_file() else target)
            )
        except FileNotFoundError:
            return TypeCheckReport(
                status="tool_missing",
                stderr="mypy not installed.",
                duration_seconds=time.time() - start,
            )
        except subprocess.TimeoutExpired:
            return TypeCheckReport(
                status="timeout",
                stderr=f"Type check timeout after {timeout}s",
                duration_seconds=time.time() - start,
            )
        except Exception as exc:
            return TypeCheckReport(status="error", stderr=str(exc), duration_seconds=time.time() - start)

        duration = time.time() - start
        stdout = proc.stdout or ""
        stderr = proc.stderr or ""

        if "No module named" in stderr or "not found" in stderr.lower():
            return TypeCheckReport(status="tool_missing", stderr=stderr, duration_seconds=duration)

        report = TypeCheckReport(stdout=stdout, stderr=stderr, duration_seconds=duration)

        # mypy يطبع: "Found X errors in Y files (checked Z source files)"
        err_match = re.search(r"Found\s+(\d+)\s+errors?\s+in\s+(\d+)\s+files?", stdout)
        if err_match:
            report.errors = int(err_match.group(1))
            report.files_checked = int(err_match.group(2))
        elif proc.returncode != 0:
            report.errors = 1 # فشل عام بدون ملخص واضح

        return report
