"""أنبوب فحص الأمان — عزل أدوات مثل bandit عن العقل."""
from __future__ import annotations
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from .base import BasePipeline


@dataclass
class SecurityReport:
    """تقرير نتائج فحص الأمان."""
    vulnerabilities: int = 0
    high_severity: int = 0
    medium_severity: int = 0
    low_severity: int = 0
    duration_seconds: float = 0.0
    stdout: str = ""
    stderr: str = ""
    status: str = "ok"  # ok, timeout, error, tool_missing

    __test__ = False  # منع pytest من تجميعه

    @property
    def is_success(self) -> bool:
        return self.status == "ok" and self.vulnerabilities == 0


class SecurityPipeline(BasePipeline):
    """تنفيذ أدوات فحص الأمان في عملية فرعية معزولة."""
    
    __test__ = False

    @classmethod
    def run(cls, target_path: Path | str, timeout: int = 30) -> SecurityReport:
        """
        تشغيل bandit على المسار المستهدف.
        
        Args:
            target_path: الملف أو المجلد المراد فحصه.
            timeout: مهلة التنفيذ بالثواني.
        """
        target = Path(target_path)
        if not target.exists():
            return SecurityReport(status="error", stderr=f"Path not found: {target}")

        start = time.time()
        try:
            # محاولة تشغيل bandit (أداة فحص أمان شائعة)
            proc = subprocess.run(
                [sys.executable, "-m", "bandit", "-r", str(target), "-f", "txt", "-q"],
                capture_output=True, text=True, timeout=timeout,
                cwd=str(target.parent if target.is_file() else target)
            )
        except FileNotFoundError:
            return SecurityReport(
                status="tool_missing",
                stderr="bandit is not installed in the environment.",
                duration_seconds=time.time() - start
            )
        except subprocess.TimeoutExpired:
            return SecurityReport(
                status="timeout",
                stderr=f"Security scan timeout after {timeout}s",
                duration_seconds=time.time() - start
            )
        except Exception as exc:
            return SecurityReport(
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
            return SecurityReport(
                status="tool_missing",
                stderr=stderr,
                duration_seconds=duration
            )
        
        report = SecurityReport(
            stdout=stdout,
            stderr=stderr,
            duration_seconds=duration
        )
        
        # bandit يطبع ملخصاً مثل: "Issue: [security_issue] ..."
        # نبحث عن عدد الثغرات في المخرجات
        import re
        
        # البحث عن نمط: "Total issues: X"
        match = re.search(r"Total issues?:\s*(\d+)", stdout)
        if match:
            report.vulnerabilities = int(match.group(1))
        
        # البحث عن الأنواع المختلفة
        high_match = re.search(r"High:\s*(\d+)", stdout)
        if high_match:
            report.high_severity = int(high_match.group(1))
            
        medium_match = re.search(r"Medium:\s*(\d+)", stdout)
        if medium_match:
            report.medium_severity = int(medium_match.group(1))
            
        low_match = re.search(r"Low:\s*(\d+)", stdout)
        if low_match:
            report.low_severity = int(low_match.group(1))
        
        # إذا لم نجد ملخصاً ولكن returncode != 0، نفترض وجود ثغرات
        if proc.returncode != 0 and report.vulnerabilities == 0:
            report.vulnerabilities = 1
            
        return report
