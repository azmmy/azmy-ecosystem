"""أنبوب قياس التغطية — عزل pytest-cov عن العقل."""
from __future__ import annotations
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from .base import BasePipeline


@dataclass
class CoverageReport:
    """تقرير نتائج قياس التغطية."""
    total_statements: int = 0
    covered_statements: int = 0
    missing_statements: int = 0
    percentage: float = 0.0
    duration_seconds: float = 0.0
    stdout: str = ""
    stderr: str = ""
    status: str = "ok"  # ok, timeout, error, tool_missing

    __test__ = False  # منع pytest من تجميعه

    @property
    def is_success(self) -> bool:
        return self.status == "ok" and self.percentage > 0


class CoveragePipeline(BasePipeline):
    """تنفيذ قياس التغطية في عملية فرعية معزولة."""
    
    __test__ = False

    @classmethod
    def run(cls, project_dir: Path | str, timeout: int = 60) -> CoverageReport:
        """
        تشغيل pytest مع --cov لقياس التغطية.
        
        Args:
            project_dir: مسار المشروع.
            timeout: مهلة التنفيذ بالثواني.
        """
        project = Path(project_dir)
        if not project.exists():
            return CoverageReport(status="error", stderr=f"Path not found: {project}")

        start = time.time()
        try:
            # تشغيل pytest مع --cov
            proc = subprocess.run(
                [
                    sys.executable, "-m", "pytest",
                    str(project), "-p", "cov", "--cov", "--cov-report=term",
                    "-q", "--no-header"
                ],
                capture_output=True, text=True, timeout=timeout,
                cwd=str(project)
            )
        except FileNotFoundError:
            return CoverageReport(
                status="tool_missing",
                stderr="pytest-cov is not installed in the environment.",
                duration_seconds=time.time() - start
            )
        except subprocess.TimeoutExpired:
            return CoverageReport(
                status="timeout",
                stderr=f"Coverage measurement timeout after {timeout}s",
                duration_seconds=time.time() - start
            )
        except Exception as exc:
            return CoverageReport(
                status="error",
                stderr=str(exc),
                duration_seconds=time.time() - start
            )

        # تحليل المخرجات
        duration = time.time() - start
        stdout = proc.stdout or ""
        stderr = proc.stderr or ""
        
        # التحقق إذا كانت الأداة غير مثبتة
        if "No module named" in stderr or "not found" in stderr.lower():
            return CoverageReport(
                status="tool_missing",
                stderr=stderr,
                duration_seconds=duration
            )
        
        report = CoverageReport(
            stdout=stdout,
            stderr=stderr,
            duration_seconds=duration
        )
        
        # البحث عن سطر TOTAL في مخرجات coverage
        import re
        
        # نمط: "TOTAL      1000    50    95%"
        match = re.search(r"TOTAL\s+(\d+)\s+(\d+)\s+(\d+)%", stdout)
        if match:
            report.total_statements = int(match.group(1))
            report.missing_statements = int(match.group(2))
            report.percentage = float(match.group(3))
            report.covered_statements = report.total_statements - report.missing_statements
            
        return report
