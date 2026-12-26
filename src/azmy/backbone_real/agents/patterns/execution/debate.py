"""Debate Pattern — مناظرة بين وكلاء + حكم."""
from __future__ import annotations
from typing import Any, Callable
from .base import Pattern, PatternResult


class DebatePattern(Pattern):
    """ينفّذ مناظرة: وكلاء يتناقشون، ثم حكم (آخر وكيل) يقرر."""

    name = "debate"

    def execute(self, agents: list[Callable], input_data: Any = None) -> PatternResult:
        if len(agents) < 2:
            return PatternResult(success=False, errors=["Debate needs at least 2 agents"])
        outputs = []
        for i, agent in enumerate(agents[:-1]):
            try:
                outputs.append(agent(input_data))
            except Exception as e:
                outputs.append(f"error: {e}")
        judge = agents[-1]
        try:
            verdict = judge(outputs)
        except Exception as e:
            return PatternResult(success=False, outputs=outputs, errors=[f"judge: {e}"])
        return PatternResult(
            success=True, outputs=outputs + [verdict],
            metadata={"debate_agents": len(agents) - 1, "verdict": verdict},
        )
