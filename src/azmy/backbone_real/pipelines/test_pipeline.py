"""أنبوب الاختبارات — عزل pytest عن العقل (لا يُحمّل المخ أي عبء تنفيذ)."""
from __future__ import annotations

import re
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from .base import BasePipeline


@dataclass
class TestReport:
    """تقرير خفيف يعود به الأنبوب إلى العقل."""

    passed: int = 0
    failed: int = 0
    errors: int = 0
    skipped: int = 0
    returncode: int | None = None
    duration_seconds: float = 0.0
    stdout: str = ""
    stderr: str = ""
    error: str = ""
    status: str = "ok"

    __test__ = False  # منع pytest من محاولة تجميعه كفئة اختبار

    @property
    def total(self) -> int:
        return self.passed + self.failed + self.errors

    @property
    def is_success(self) -> bool:
        if self.error or self.status in ("timeout", "error"):
            return False
        if self.status in ("no-tests-directory", "no-test-files"):
            return True
        return self.returncode in (0, 5) and self.failed == 0 and self.errors == 0


class TestPipeline(BasePipeline):
    """تنفيذ pytest في عملية فرعية معزولة completely."""

    __test__ = False

    @classmethod
    def run(cls, project_dir: Path | None = None, timeout: int = 60) -> TestReport:
        if project_dir is None:
            project_dir = Path.cwd()
        project_dir = Path(project_dir)

        tests_dir = project_dir / "tests"
        if not tests_dir.exists():
            return TestReport(status="no-tests-directory")
        if not list(tests_dir.glob("test_*.py")):
            return TestReport(status="no-test-files")

        start = time.time()
        try:
            proc = subprocess.run(
                [
                    sys.executable, "-m", "pytest",
                    str(tests_dir.resolve()),
                    "-q", "--no-header", "-p", "no:cacheprovider",
                ],
                capture_output=True, text=True, timeout=timeout,
                cwd=str(project_dir),
            )
        except subprocess.TimeoutExpired:
            return TestReport(
                status="timeout",
                error=f"pytest timeout after {timeout}s",
                duration_seconds=time.time() - start,
            )
        except Exception as exc:
            return TestReport(
                status="error",
                error=str(exc),
                duration_seconds=time.time() - start,
            )

        return cls._parse(proc, time.time() - start)

    @staticmethod
    def _parse(proc, duration: float) -> TestReport:
        stdout = getattr(proc, "stdout", "") or ""
        stderr = getattr(proc, "stderr", "") or ""
        report = TestReport(
            returncode=getattr(proc, "returncode", None),
            stdout=stdout,
            stderr=stderr,
            duration_seconds=duration,
        )
        for attr, pattern in (
            ("passed", r"(\d+)\s+passed"),
            ("failed", r"(\d+)\s+failed"),
            ("errors", r"(\d+)\s+errors?"),
            ("skipped", r"(\d+)\s+skipped"),
        ):
            m = re.search(pattern, stdout)
            if m:
                setattr(report, attr, int(m.group(1)))
        return report
