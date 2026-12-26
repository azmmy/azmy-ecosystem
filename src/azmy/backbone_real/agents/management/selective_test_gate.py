"""بوابة الاختبارات الانتقائية للمرحلة 7."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Iterable, List, Optional


class SelectiveTestGate:
    """يشغّل ملفات الاختبار المحددة للسياق فقط أثناء العمل ويحصر الحزمة الكاملة بـ commit/release."""

    def __init__(self, project_dir: Optional[Path] = None) -> None:
        self.project_dir = Path(project_dir) if project_dir else Path.cwd()

    @staticmethod
    def normalize_targets(test_files: Iterable[str]) -> List[str]:
        normalized: List[str] = []
        for target in test_files:
            cleaned = str(target).strip()
            if cleaned and cleaned not in normalized:
                normalized.append(cleaned)
        return normalized

    def partition_targets(self, test_files: Iterable[str]) -> tuple[List[str], List[str]]:
        targets = self.normalize_targets(test_files)
        existing = [t for t in targets if (self.project_dir / t).exists()]
        missing = [t for t in targets if not (self.project_dir / t).exists()]
        return existing, missing

    def filter_existing_targets(self, test_files: Iterable[str]) -> List[str]:
        existing, _ = self.partition_targets(test_files)
        return existing

    def run_scoped(self, test_files: Iterable[str], timeout: int = 60) -> dict:
        existing, missing = self.partition_targets(test_files)
        if not existing:
            return {
                "ran": False,
                "passed": True,
                "returncode": 0,
                "targets": [],
                "skipped_missing": missing,
            }
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", *existing],
            cwd=self.project_dir,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return {
            "ran": True,
            "passed": proc.returncode == 0,
            "returncode": proc.returncode,
            "targets": existing,
            "skipped_missing": missing,
            "stdout": proc.stdout.strip(),
            "stderr": proc.stderr.strip(),
        }
