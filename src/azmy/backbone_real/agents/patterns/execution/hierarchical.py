"""Hierarchical Pattern — مدير يوزّع على مرؤوسين."""
from __future__ import annotations
from typing import Any, Callable
from .base import Pattern, PatternResult


class HierarchicalPattern(Pattern):
    """مدير (أول وكيل) يوزّع المهام على مرؤوسين."""

    name = "hierarchical"

    def execute(self, agents: list[Callable], input_data: Any = None) -> PatternResult:
        if len(agents) < 2:
            return PatternResult(success=False, errors=["Hierarchical needs manager + workers"])
        manager = agents[0]
        workers = agents[1:]
        try:
            plan = manager(input_data)
        except Exception as e:
            return PatternResult(success=False, errors=[f"manager: {e}"])
        worker_results = []
        for worker in workers:
            try:
                worker_results.append(worker(plan))
            except Exception as e:
                worker_results.append(f"error: {e}")
        return PatternResult(
            success=True, outputs=[plan] + worker_results,
            metadata={"manager": manager.__name__, "workers": len(workers)},
        )
