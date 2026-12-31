"""موزع اختبارات على الأنوية الخمس (Parallel Physical Execution).

يستخدم ProcessPoolExecutor للتشغيل الحقيقي على CPU cores متعددة.
"""
from __future__ import annotations

import subprocess
import concurrent.futures
import time
from dataclasses import dataclass, field
from typing import Dict


KERNEL_MARKERS: Dict[str, str] = {
    "kernel.gateway": "kernel_gateway",
    "kernel.compiler": "kernel_compiler",
    "kernel.registry": "kernel_registry",
    "kernel.runtime": "kernel_runtime",
    "kernel.telemetry": "kernel_telemetry",
}


@dataclass
class KernelTestResult:
    kernel_id: str
    marker: str
    returncode: int
    passed: int = 0
    failed: int = 0
    skipped: int = 0
    duration_seconds: float = 0.0

    @property
    def success(self) -> bool:
        return self.returncode == 0


@dataclass
class DistributedTestReport:
    results: Dict[str, KernelTestResult] = field(default_factory=dict)
    total_duration: float = 0.0

    @property
    def total_passed(self) -> int:
        return sum(r.passed for r in self.results.values())

    @property
    def total_failed(self) -> int:
        return sum(r.failed for r in self.results.values())

    @property
    def all_passed(self) -> bool:
        return all(r.success for r in self.results.values())

    def summary(self) -> str:
        lines = [
            "╔══════════════════════════════════════════════════════╗",
            "║  تقرير الاختبارات الموزعة (Physical Parallelism)     ║",
            "╚══════════════════════════════════════════════════════╝",
            "",
        ]
        for kid, r in self.results.items():
            status = "✅" if r.success else "❌"
            lines.append(f"{status} {kid}: {r.passed} passed, {r.failed} failed ({r.duration_seconds:.1f}s)")
        lines.append("")
        lines.append(f"📊 Total: {self.total_passed} passed, {self.total_failed} failed")
        lines.append(f"⏱️  Duration: {self.total_duration:.1f}s")
        return "\n".join(lines)


def _run_kernel_tests_worker(kernel_id: str, marker: str, extra_args: str) -> KernelTestResult:
    """دالة worker تُنفَّذ في عملية منفصلة."""
    cmd = f"pytest tests/ -m {marker} {extra_args} -v --tb=short"
    start = time.time()
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    duration = time.time() - start

    passed = failed = skipped = 0
    for line in result.stdout.split("\n"):
        if "passed" in line:
            parts = line.split()
            for i, part in enumerate(parts):
                if part == "passed" and i > 0:
                    try:
                        passed = int(parts[i-1])
                    except (ValueError, IndexError):
                        pass
                elif part == "failed" and i > 0:
                    try:
                        failed = int(parts[i-1])
                    except (ValueError, IndexError):
                        pass

    return KernelTestResult(
        kernel_id=kernel_id, marker=marker, returncode=result.returncode,
        passed=passed, failed=failed, skipped=skipped, duration_seconds=duration,
    )


def run_distributed_tests(
    parallel: bool = True,
    extra_args: str = "",
    use_processes: bool = True,
) -> DistributedTestReport:
    """تشغيل الاختبارات موزعة على الأنوية.

    Args:
        parallel: تشغيل متوازٍ
        extra_args: معاملات pytest إضافية
        use_processes: True = ProcessPoolExecutor (أسرع), False = ThreadPoolExecutor
    """
    report = DistributedTestReport()
    start = time.time()

    if not parallel:
        for kid, marker in KERNEL_MARKERS.items():
            report.results[kid] = _run_kernel_tests_worker(kid, marker, extra_args)
    else:
        ExecutorClass = (
            concurrent.futures.ProcessPoolExecutor
            if use_processes
            else concurrent.futures.ThreadPoolExecutor
        )
        with ExecutorClass(max_workers=5) as executor:
            futures = {
                executor.submit(_run_kernel_tests_worker, kid, marker, extra_args): kid
                for kid, marker in KERNEL_MARKERS.items()
            }
            for future in concurrent.futures.as_completed(futures):
                kid = futures[future]
                report.results[kid] = future.result()

    report.total_duration = time.time() - start
    return report


def run_kernel_tests(kernel_id: str, marker: str, extra_args: str = "", parallel: bool = True) -> KernelTestResult:
    """واجهة متوافقة مع الإصدارات السابقة."""
    report = run_distributed_tests(parallel=parallel, extra_args=extra_args)
    return report.results.get(kernel_id, KernelTestResult(kernel_id=kernel_id, marker=marker, returncode=-1))
