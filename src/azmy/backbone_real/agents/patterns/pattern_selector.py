"""منتقي الباترنز — يختار الباترن والوكيل والأنابيب والاختبارات الخاصة بالسياق فقط."""
from __future__ import annotations

from typing import Any, Dict, Optional

from ..base import BaseAgent
from ..selection.specialist_selector import SpecialistSelectorAgent
from ..selection.test_selector import TestSelectorAgent
from .pattern_registry import PatternRegistry, PatternSpec


class PatternSelector(BaseAgent):
    """ينتقي الباترن المناسب للسياق ثم يضبط منتقي الوكلاء والاختبارات على نطاقه."""

    def __init__(self, registry: Optional[PatternRegistry] = None) -> None:
        super().__init__(name="PatternSelector")
        self.registry = registry or PatternRegistry()

    def _match_score(self, spec: PatternSpec, input_type: str, task: str) -> int:
        """حساب تطابق الباترن مع نوع المدخل والمهمة والوكلاء المسجلين."""
        score = 0
        if (input_type, task) in spec.specialists:
            score += 10
        if input_type in spec.input_types:
            score += 4
        if task in spec.tasks:
            score += 4
        if not spec.input_types and not spec.tasks and (input_type, task) not in spec.specialists:
            return 0
        return score

    def select(
        self,
        input_type: str,
        task: str,
        preferred_pattern: Optional[str] = None,
    ) -> Dict[str, Any]:
        """انتقاء الباترن الأنسب وإرجاع الوكيل والأنابيب والاختبارات الخاصة به فقط."""
        self.add_step(
            "select_pattern",
            f"Selecting pattern for ({input_type}, {task}), preferred={preferred_pattern}",
        )

        chosen: Optional[PatternSpec] = None
        if preferred_pattern:
            candidate = self.registry.get_pattern(preferred_pattern)
            if candidate is not None:
                chosen = candidate

        if chosen is None:
            best_score = 0
            for spec in self.registry._patterns.values():
                score = self._match_score(spec, input_type, task)
                if score > best_score:
                    best_score = score
                    chosen = spec

        if chosen is None:
            self.make_decision(
                "pattern_not_found",
                f"No matching pattern for ({input_type}, {task})",
                confidence=1.0,
            )
            return {
                "found": False,
                "pattern_name": None,
                "specialist": {"found": False, "reason": "No matching pattern"},
                "pipelines": [],
                "test_files": [],
                "reason": f"No pattern matches input_type={input_type}, task={task}",
            }

        specialist_selector = SpecialistSelectorAgent()
        for (s_type, s_task), (agent_name, agent_fn) in chosen.specialists.items():
            specialist_selector.register_specialist(s_type, s_task, agent_name, agent_fn)
        specialist_result = specialist_selector.select(input_type, task)

        test_selector = TestSelectorAgent()
        if chosen.tests:
            test_selector.register_tests(input_type, task, list(chosen.tests))
        selected_tests = list(chosen.tests) if chosen.tests else []

        self.make_decision(
            "pattern_selected",
            f"Selected pattern '{chosen.name}' for ({input_type}, {task})",
            confidence=1.0,
            pattern=chosen.name,
            specialist_found=specialist_result.get("found", False),
            tests_count=len(selected_tests),
        )

        return {
            "found": True,
            "pattern_name": chosen.name,
            "specialist": specialist_result,
            "pipelines": list(chosen.pipelines),
            "test_files": selected_tests,
            "metadata": dict(chosen.metadata),
        }
