"""منسق الاختبارات الانتقائية — يربط PatternSelector بـ SelectiveTestGate."""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from pathlib import Path

from ..base import BaseAgent
from ..patterns.pattern_selector import PatternSelector
from ..patterns.pattern_registry import PatternRegistry
from .selective_test_gate import SelectiveTestGate


class PatternTestRunner(BaseAgent):
    """ينسق انتقاء الاختبارات وتشغيلها الانتقائي بناءً على السياق."""

    def __init__(
        self,
        registry: Optional[PatternRegistry] = None,
        project_dir: Optional[Path] = None,
    ) -> None:
        super().__init__(name="PatternTestRunner")
        self.pattern_selector = PatternSelector(registry=registry)
        self.test_gate = SelectiveTestGate(project_dir=project_dir)

    def run_selective_tests(
        self,
        input_type: str,
        task: str,
        preferred_pattern: Optional[str] = None,
        timeout: int = 60,
    ) -> Dict[str, Any]:
        """
        انتقاء الاختبارات المناسبة للسياق ثم تشغيلها انتقائياً.
        
        Args:
            input_type: نوع المدخل (image, video, code, ...)
            task: المهمة المطلوبة (extract_text, analyze, ...)
            preferred_pattern: اسم الباترن المفضل (اختياري)
            timeout: مهلة التشغيل بالثواني
            
        Returns:
            قاموس يحتوي على نتائج الانتقاء والتشغيل
        """
        self.add_step(
            "start_selective_run",
            f"Running selective tests for ({input_type}, {task})",
        )

        # 1. انتقاء الباترن والاختبارات
        selection_result = self.pattern_selector.select(
            input_type=input_type,
            task=task,
            preferred_pattern=preferred_pattern,
        )

        if not selection_result.get("found"):
            self.make_decision(
                "no_pattern_found",
                f"No pattern found for ({input_type}, {task})",
                confidence=1.0,
            )
            return {
                "selection": selection_result,
                "test_run": {
                    "ran": False,
                    "passed": True,
                    "reason": "No matching pattern",
                },
            }

        test_files = selection_result.get("test_files", [])
        pattern_name = selection_result.get("pattern_name")

        # 2. تشغيل الاختبارات انتقائياً
        test_result = self.test_gate.run_scoped(test_files, timeout=timeout)

        self.make_decision(
            "selective_run_completed",
            f"Ran {len(test_files)} tests for pattern '{pattern_name}'",
            confidence=1.0,
            pattern=pattern_name,
            tests_count=len(test_files),
            passed=test_result.get("passed", False),
        )

        return {
            "selection": selection_result,
            "test_run": test_result,
        }
