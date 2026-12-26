"""Sequential Pattern — تنفيذ تسلسلي A → B → C."""
from __future__ import annotations
from typing import Any, Callable
from .base import Pattern, PatternResult


class SequentialPattern(Pattern):
    """ينفّذ الوكلاء بالتسلسل، كل واحد يأخذ ناتج السابق."""

    name = "sequential"

    def execute(self, agents: list[Callable], input_data: Any = None) -> PatternResult:
        outputs = []
        current = input_data
        for agent in agents:
            try:
                current = agent(current)
                outputs.append(current)
            except Exception as e:
                return PatternResult(
                    success=False, outputs=outputs,
                    errors=[f"{agent.__name__}: {e}"],
                    metadata={"failed_at": agent.__name__},
                )
        return PatternResult(success=True, outputs=outputs, metadata={"count": len(agents)})
