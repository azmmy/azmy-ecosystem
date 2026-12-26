from __future__ import annotations

from dataclasses import dataclass

try:
    from backbone_agents.domain.manifest_protocol import ScopedTestPlan
except ModuleNotFoundError:
    from azmy.backbone_real.domain.manifest_protocol import ScopedTestPlan


@dataclass(frozen=True)
class TestExecutionDirective:
    """تعليمات تنفيذ الاختبارات المحصورة بالسياق أو المشروطة ببوابة."""

    domain: str
    targets: tuple[str, ...]
    mode: str
    allowed: bool
    reason: str


def plan_scoped_execution(
    plan: ScopedTestPlan,
    *,
    gate: str | None = None,
    explicit_full: bool = False,
) -> TestExecutionDirective:
    """يحدد مسار تشغيل الاختبارات: موضعي للسياق أثناء المهمة، أو كامل عند بوابات commit/release."""
    is_gate = (gate or "").strip().lower() in {"commit", "release"}

    if plan.is_full_suite or explicit_full:
        if not is_gate and not explicit_full:
            return TestExecutionDirective(
                domain=plan.domain,
                targets=(),
                mode="blocked_unscoped",
                allowed=False,
                reason="full_suite_requires_commit_or_release_gate",
            )
        return TestExecutionDirective(
            domain=plan.domain,
            targets=plan.selected_tests,
            mode="full_suite_gated",
            allowed=True,
            reason="approved_gate_or_explicit_full",
        )

    return TestExecutionDirective(
        domain=plan.domain,
        targets=plan.selected_tests,
        mode="context_scoped",
        allowed=True,
        reason=plan.reason,
    )
