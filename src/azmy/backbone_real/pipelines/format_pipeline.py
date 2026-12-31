"""أنبوب التنسيق — عزل أدوات مثل black/ruff عن العقل."""
from __future__ import annotations
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from .base import BasePipeline

@dataclass
class FormatReport:
    """تقرير نتائج التنسيق."""
    files_formatted: int = 0
    files_left_unchanged: int = 0
    duration_seconds: float = 0.0
    stdout: str = ""
    stderr: str = ""
    status: str = "ok"  # ok, timeout, error, tool_missing

    __test__ = False

    @property
    def is_success(self) -> bool:
        return self.status == "ok"

class FormatPipeline(BasePipeline):
    """تنفيذ أدوات التنسيق في عملية فرعية معزولة."""
    __test__ = False

    @classmethod
    def run(cls, target_path: Path | str, timeout: int = 30) -> FormatReport:
        target = Path(target_path)
        if not target.exists():
            return FormatReport(status="error", stderr=f"Path not found: {target}")

        start = time.time()
        try:
            # محاولة تشغيل black (أو يمكن استبداله بـ ruff format)
            proc = subprocess.run(
                [sys.executable, "-m", "black", str(target), "--quiet", "--check"],
                capture_output=True, text=True, timeout=timeout,
                cwd=str(target.parent if target.is_file() else target)
            )
        except FileNotFoundError:
            return FormatReport(
                status="tool_missing",
                stderr="black is not installed.",
                duration_seconds=time.time() - start,
            )
        except subprocess.TimeoutExpired:
            return FormatReport(
                status="timeout",
                stderr=f"Formatting timeout after {timeout}s",
                duration_seconds=time.time() - start,
            )
        except Exception as exc:
            return FormatReport(status="error", stderr=str(exc), duration_seconds=time.time() - start)

        duration = time.time() - start
        stdout = proc.stdout or ""
        stderr = proc.stderr or ""

        if "No module named" in stderr or "not found" in stderr.lower():
            return FormatReport(status="tool_missing", stderr=stderr, duration_seconds=duration)

        report = FormatReport(stdout=stdout, stderr=stderr, duration_seconds=duration, status="ok")

        # black يعيد 0 إذا كان كل شيء منسقاً، و 1 إذا كان هناك ملفات تحتاج تنسيقاً
        # في كلا الحالتين نعتبر العملية "ناجحة" من ناحية عدم انهيار الأنبوب
        import re
        match = re.search(r"would reformat (\d+) file", stdout)
        if match:
            report.files_formatted = int(match.group(1))
        elif "would reformat" in stdout:
            report.files_formatted = 1 # تقدير تقريبي

        match2 = re.search(r"(\d+) files? would be left unchanged", stdout)
        if match2:
            report.files_left_unchanged = int(match2.group(1))

        return report
