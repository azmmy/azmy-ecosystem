from __future__ import annotations

import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

try:
    from backbone_agents.domain.domain_dispatcher import DomainExecutionPlan
except ModuleNotFoundError:
    from azmy.backbone_real.domain.domain_dispatcher import DomainExecutionPlan
try:
    from backbone_agents.domain.scoped_test_runner import TestExecutionDirective, plan_scoped_execution
except ModuleNotFoundError:
    from azmy.backbone_real.domain.scoped_test_runner import TestExecutionDirective, plan_scoped_execution
try:
    from backbone_agents.pipelines.test_pipeline import TestPipeline, TestReport
except ModuleNotFoundError:
    from azmy.backbone_real.pipelines.test_pipeline import TestPipeline, TestReport


@dataclass(frozen=True)
class DomainPipelineExecutionResult:
    """نتيجة تنفيذ خطة المجال عبر الأنابيب الموضعية دون إثقال النواة."""

    domain: str
    directive: TestExecutionDirective
    executed_pipelines: tuple[str, ...]
    test_reports: dict[str, TestReport] = field(default_factory=dict)
    skipped: bool = False
    skip_reason: str = ""


def _run_target_with_test_pipeline(target: str, timeout: int = 60) -> TestReport:
    """يشغّل هدفاً موضعيّاً (مجلد مشروع أو ملف اختبار) عبر TestPipeline وعملية pytest معزولة."""
    target_path = Path(target)
    if target_path.is_dir():
        return TestPipeline.run(target_path, timeout=timeout)

    if not target_path.exists():
        return TestReport(
            status="no-test-files",
            error=f"target_not_found:{target}",
        )

    start = time.time()
    try:
        proc = subprocess.run(
            [
                sys.executable,
                "-m",
                "pytest",
                str(target_path.resolve()),
                "-q",
                "--no-header",
                "-p",
                "no:cacheprovider",
            ],
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=str(Path.cwd()),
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

    return TestPipeline._parse(proc, time.time() - start)


def execute_domain_test_directive(
    directive: TestExecutionDirective,
    *,
    test_runner: Callable[[str], TestReport] | None = None,
) -> DomainPipelineExecutionResult:
    """ينفّذ فقط الأهداف المعتمدة في TestExecutionDirective عبر TestPipeline."""
    runner = test_runner or _run_target_with_test_pipeline

    if not directive.allowed:
        return DomainPipelineExecutionResult(
            domain=directive.domain,
            directive=directive,
            executed_pipelines=(),
            test_reports={},
            skipped=True,
            skip_reason=directive.reason,
        )

    if not directive.targets:
        return DomainPipelineExecutionResult(
            domain=directive.domain,
            directive=directive,
            executed_pipelines=("test_pipeline",),
            test_reports={},
            skipped=True,
            skip_reason="no_scoped_tests_selected",
        )

    reports: dict[str, TestReport] = {}
    for target in directive.targets:
        reports[target] = runner(target)

    return DomainPipelineExecutionResult(
        domain=directive.domain,
        directive=directive,
        executed_pipelines=("test_pipeline",),
        test_reports=reports,
        skipped=False,
    )


def run_plan_scoped_tests(
    plan: DomainExecutionPlan,
    *,
    gate: str | None = None,
    explicit_full: bool = False,
    test_runner: Callable[[str], TestReport] | None = None,
) -> DomainPipelineExecutionResult:
    """يفرز ويُنفّذ اختبارات DomainExecutionPlan وفق السياق أو بوابة commit/release."""
    directive = plan_scoped_execution(
        plan.test_plan,
        gate=gate,
        explicit_full=explicit_full,
    )
    return execute_domain_test_directive(directive, test_runner=test_runner)


def run_routed_payload_tests(
    router: Any,
    payload: Any,
    *,
    gate: str | None = None,
    explicit_full: bool = False,
    extra_pipelines: tuple[str, ...] = (),
    test_runner: Callable[[str], TestReport] | None = None,
) -> DomainPipelineExecutionResult:
    """يوجّه مدخلاً خاماً عبر SimpleIngressIdentityAgent ثم ينفّذ خطة الاختبار الموضعية وفق البوابة."""
    plan = router.route_and_prepare(payload, extra_pipelines=extra_pipelines)
    return run_plan_scoped_tests(
        plan,
        gate=gate,
        explicit_full=explicit_full,
        test_runner=test_runner,
    )
