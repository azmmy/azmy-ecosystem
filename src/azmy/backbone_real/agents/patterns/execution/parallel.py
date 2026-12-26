"""Parallel Pattern — تنفيذ متوازٍ (كل وكيل يأخذ نفس المدخل)."""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Callable
from .base import Pattern, PatternResult


class ParallelPattern(Pattern):
    """ينفّذ الوكلاء بالتوازي، كل واحد يأخذ نفس المدخل."""

    name = "parallel"

    def execute(self, agents: list[Callable], input_data: Any = None) -> PatternResult:
        outputs = []
        errors = []
        with ThreadPoolExecutor(max_workers=len(agents) or 1) as executor:
            futures = {executor.submit(agent, input_data): agent for agent in agents}
            for future in as_completed(futures):
                agent = futures[future]
                try:
                    outputs.append(future.result())
                except Exception as e:
                    errors.append(f"{agent.__name__}: {e}")
        return PatternResult(
            success=len(errors) == 0,
            outputs=outputs, errors=errors,
            metadata={"count": len(agents), "failed": len(errors)},
        )
