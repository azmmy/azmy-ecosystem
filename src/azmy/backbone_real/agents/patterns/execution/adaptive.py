"""Adaptive Pattern — يختار النمط المناسب ديناميكياً."""
from __future__ import annotations
from typing import Any, Callable
from .base import Pattern, PatternResult
from .sequential import SequentialPattern
from .parallel import ParallelPattern


class AdaptivePattern(Pattern):
    """يختار Sequential أو Parallel بناءً على عدد الوكلاء."""

    name = "adaptive"

    def __init__(self, parallel_threshold: int = 3) -> None:
        """
        Args:
            parallel_threshold: عدد الوكلاء الذي عنده يتم اختيار Parallel (افتراضي: 3)
        """
        self.parallel_threshold = parallel_threshold

    def execute(self, agents: list[Callable], input_data: Any = None) -> PatternResult:
        if len(agents) >= self.parallel_threshold:
            result = ParallelPattern().execute(agents, input_data)
            result.metadata["chosen"] = "parallel"
            result.metadata["threshold"] = self.parallel_threshold
        else:
            result = SequentialPattern().execute(agents, input_data)
            result.metadata["chosen"] = "sequential"
            result.metadata["threshold"] = self.parallel_threshold
        return result
