"""Tests for Phase 1-a lazy Classifier and Pattern Detection APIs."""

import pytest


def test_classifier_lazy_export() -> None:
    from azmy.agents import classifier

    assert hasattr(classifier, "InputClassifier")


def test_patterns_lazy_exports() -> None:
    from azmy.agents import patterns

    for sym in (
        "PatternSpec",
        "PatternRegistry",
        "PatternSelector",
        "bootstrap_default_patterns",
    ):
        assert hasattr(patterns, sym)


def test_learning_patterns_lazy_exports() -> None:
    from azmy.learning import patterns

    for sym in ("Pattern", "PatternRecognizer"):
        assert hasattr(patterns, sym)


def test_unknown_attr_raises() -> None:
    from azmy.agents import classifier, patterns
    from azmy.learning import patterns as learning_patterns

    with pytest.raises(AttributeError):
        _ = classifier.DoesNotExist
    with pytest.raises(AttributeError):
        _ = patterns.DoesNotExist
    with pytest.raises(AttributeError):
        _ = learning_patterns.DoesNotExist
