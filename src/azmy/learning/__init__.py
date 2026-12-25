"""azmy.learning — Learning module wrapper over backbone_agents.learning.

Exports:
    LearningAdapter — unified adapter
    PatternRecognizer, Pattern, AdaptiveOptimizer, FeedbackCollector, FeedbackEntry
"""

from __future__ import annotations

from .adapter import LearningAdapter

__all__ = ["LearningAdapter"]
__version__ = "3.17.0"
