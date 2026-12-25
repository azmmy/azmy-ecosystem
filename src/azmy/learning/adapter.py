"""LearningAdapter — wraps backbone_agents.learning (optional)."""

from __future__ import annotations

from typing import Any

from .contracts import LearningResponse, LearningStatus


class LearningUnavailableError(RuntimeError):
    """Raised when backbone learning modules are unavailable in strict mode."""


class LearningAdapter:
    """Unified adapter for backbone_agents.learning.

    Lazy-loads PatternRecognizer, AdaptiveOptimizer, FeedbackCollector.
    Works without backbone (returns ok=False, error=...).
    """

    def __init__(self, allow_fallback: bool = True) -> None:
        self.allow_fallback: bool = bool(allow_fallback)
        self._loaded: bool = False
        self.backbone_linked: bool = False
        self._pattern_recognizer: Any = None
        self._adaptive_optimizer: Any = None
        self._feedback_collector: Any = None
        self._load_error: str | None = None

    def _lazy_load(self) -> None:
        if self._loaded:
            return
        try:
            from azmy.backbone_real.learning.adaptive_optimizer import (
                AdaptiveOptimizer,
            )
            from azmy.backbone_real.learning.feedback_collector import (
                FeedbackCollector,
            )
            from azmy.backbone_real.learning.pattern_recognizer import (
                PatternRecognizer,
            )

            self._pattern_recognizer = PatternRecognizer()
            self._adaptive_optimizer = AdaptiveOptimizer()
            self._feedback_collector = FeedbackCollector()
            self.backbone_linked = True
        except ImportError as e:
            self._load_error = str(e)
            self.backbone_linked = False
        except (
            AttributeError,
            RuntimeError,
            ValueError,
            TypeError,
            OSError,
        ) as e:
            self._load_error = f"{type(e).__name__}: {e}"
            self.backbone_linked = False
        self._loaded = True
        if not self.backbone_linked and not self.allow_fallback:
            raise LearningUnavailableError(
                self._load_error or "backbone learning unavailable"
            )

    def status(self) -> LearningStatus:
        self._lazy_load()
        return LearningStatus(
            available=self.backbone_linked,
            mode="backbone_local" if self.backbone_linked else "fallback",
            reason=self._load_error,
        )

    def analyze(self, sequence: list[str]) -> LearningResponse:
        """Record sequence + return top patterns."""
        self._lazy_load()
        if not self.backbone_linked:
            return LearningResponse(ok=False, patterns=[], error=self._load_error)
        try:
            self._pattern_recognizer.record_sequence(sequence)
            patterns = self._pattern_recognizer.get_top_patterns(limit=5)
            return LearningResponse(
                ok=True,
                patterns=[p.sequence for p in patterns],
                error=None,
            )
        except (
            AttributeError,
            RuntimeError,
            ValueError,
            TypeError,
            KeyError,
        ) as e:
            return LearningResponse(
                ok=False, patterns=[], error=f"{type(e).__name__}: {e}"
            )
