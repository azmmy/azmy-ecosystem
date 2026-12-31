"""أنبوب الفحص النحوي (Linting) — عزل أدوات مثل flake8 عن العقل."""
from __future__ import annotations
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from .base import BasePipeline


@dataclass
class LintReport:
    """تقرير نتائج الفحص النحوي."""
    errors: int = 0
    warnings: int = 0
    duration_seconds: float = 0.0
    stdout: str = ""
    stderr: str = ""
    status: str = "ok"  # ok, timeout, error, tool_missing

    __test__ = False  # منع pytest من تجميعه

    @property
    def is_success(self) -> bool:
        return self.status == "ok" and self.errors == 0


class LintPipeline(BasePipeline):
    """تنفيذ أدوات الفحص النحوي في عملية فرعية معزولة."""

    __test__ = False

    @classmethod
    def run(cls, target_path: Path | str, timeout: int = 30) -> LintReport:
        """
        تشغيل flake8 على المسار المستهدف.

        Args:
            target_path: الملف أو المجلد المراد فحصه.
            timeout: مهلة التنفيذ بالثواني.
        """
        target = Path(target_path)
        if not target.exists():
            return LintReport(status="error", stderr=f"Path not found: {target}")

        start = time.time()
        try:
            # محاولة تشغيل flake8 (أداة شائعة وخفيفة)
            proc = subprocess.run(
                [
                sys.executable, "-m", "flake8", str(target),
                "--count", "--select=E9,F63,F7,F82",
                "--show-source", "--statistics",
            ],
                capture_output=True, text=True, timeout=timeout,
                cwd=str(target.parent if target.is_file() else target)
            )
        except FileNotFoundError:
            # إذا لم تكن الأداة مثبتة، نعتبرها تحذيراً وليس خطأ فادحاً في البنية
            return LintReport(
                status="tool_missing",
                warnings=1,
                stderr="flake8 is not installed in the environment.",
                duration_seconds=time.time() - start
            )
        except subprocess.TimeoutExpired:
            return LintReport(
                status="timeout",
                stderr=f"Linting timeout after {timeout}s",
                duration_seconds=time.time() - start
            )
        except Exception as exc:
            return LintReport(
                status="error",
                stderr=str(exc),
                duration_seconds=time.time() - start
            )

        # تحليل المخرجات (flake8 يعيد 0 إذا كان نظيفاً، أو عدد الأخطاء)
        duration = time.time() - start
        stdout = proc.stdout or ""
        stderr = proc.stderr or ""

        # التحقق إذا كانت الأداة غير مثبتة
        if "No module named" in stderr or "not found" in stderr.lower():
            return LintReport(
                status="tool_missing",
                warnings=1,
                stderr=stderr,
                duration_seconds=duration
            )

        report = LintReport(
            stdout=stdout,
            stderr=stderr,
            duration_seconds=duration
        )

        # flake8 مع خيار --count يطبع عدد الأخطاء في السطر الأخير
        import re
        match = re.search(r"(\d+)\s+errors?", stdout)
        if match:
            report.errors = int(match.group(1))

        if proc.returncode != 0 and report.errors == 0:
            # هناك أخطاء نحوية حادة (مثل E9, F63) لم تحسب في الإحصائية العادية
            report.errors = 1

        return report
