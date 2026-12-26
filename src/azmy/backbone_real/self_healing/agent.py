"""وكيل الشفاء الذاتي — يستخدم الأنابيب المعزولة للفحص."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from ..pipelines import TestPipeline


@dataclass
class HealingDecision:
    """قرار الوكيل بعد فحص الكود."""
    accepted: bool
    reason: str
    test_report: Optional[TestPipeline.__annotations__['return']] = None


class SelfHealingAgent:
    """وكيل خفيف الوزن يفوض فحص الاختبارات إلى TestPipeline."""

    def __init__(self, project_dir: Path):
        self.project_dir = Path(project_dir)

    def evaluate_generated_code(self, test_content: str, test_filename: str = "test_generated.py") -> HealingDecision:
        """
        تقييم الكود المُولَّد عبر تشغيله في أنبوب الاختبارات المعزول.
        
        Args:
            test_content: محتوى ملف الاختبار المُولَّد.
            test_filename: اسم ملف الاختبار (افتراضي: test_generated.py).
            
        Returns:
            HealingDecision: قرار القبول أو الرفض مع التقرير.
        """
        # 1. إعداد بيئة الاختبار مؤقتاً
        tests_dir = self.project_dir / "tests"
        tests_dir.mkdir(parents=True, exist_ok=True)
        test_file = tests_dir / test_filename
        test_file.write_text(test_content, encoding="utf-8")

        # 2. تفويض الفحص للأنبوب المعزول (عقل خفيف، أنبوب ثقيل)
        report = TestPipeline.run(project_dir=self.project_dir, timeout=30)

        # 3. اتخاذ القرار بناءً على تقرير الأنبوب
        if report.is_success:
            return HealingDecision(
                accepted=True,
                reason=f"نجح الفحص: {report.passed} اختباراً",
                test_report=report,
            )
        else:
            error_details = report.stderr[:200] if report.stderr else report.stdout[:200]
            return HealingDecision(
                accepted=False,
                reason=f"فشل الفحص: {report.failed} فشل، {report.errors} أخطاء. التفاصيل: {error_details}",
                test_report=report,
            )

    def cleanup_test(self, test_filename: str = "test_generated.py") -> None:
        """تنظيف ملف الاختبار المؤقت بعد التقييم."""
        test_file = self.project_dir / "tests" / test_filename
        if test_file.exists():
            test_file.unlink()
