"""Execution Patterns — استراتيجيات تنفيذ المهام بين الوكلاء."""
from .base import Pattern, PatternResult
from .sequential import SequentialPattern
from .parallel import ParallelPattern
from .adaptive import AdaptivePattern
from .debate import DebatePattern
from .hierarchical import HierarchicalPattern

__all__ = [
    "Pattern",
    "PatternResult",
    "SequentialPattern",
    "ParallelPattern",
    "AdaptivePattern",
    "DebatePattern",
    "HierarchicalPattern",
]
