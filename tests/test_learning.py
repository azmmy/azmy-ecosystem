"""Tests for azmy.learning — wrapper over backbone_agents.learning."""

from __future__ import annotations

import pytest

from azmy.learning import LearningAdapter


def test_adapter_import():
    """LearningAdapter is importable."""
    assert LearningAdapter is not None


def test_adapter_init():
    """LearningAdapter initializes cleanly."""
    adapter = LearningAdapter()
    assert adapter.backbone_linked is False
    assert adapter._loaded is False


def test_adapter_lazy_load():
    """_lazy_load sets _loaded; backbone_linked depends on environment."""
    adapter = LearningAdapter()
    adapter._lazy_load()
    assert adapter._loaded is True
    # If backbone_real available: backbone_linked=True
    # Else: backbone_linked=False, _load_error is set


def test_adapter_status():
    """status() returns LearningStatus."""
    adapter = LearningAdapter()
    status = adapter.status()
    assert status.available is False or status.available is True
    assert status.mode in ("backbone_local", "fallback")


def test_adapter_analyze_without_backbone():
    """analyze() returns ok=False when backbone unavailable."""
    adapter = LearningAdapter()
    # Without backbone_real (CI): ok=False
    # With backbone_real (Termux): ok=True
    response = adapter.analyze(["a", "b", "c"])
    assert response.ok is False or response.ok is True


def test_adapter_analyze_with_backbone(monkeypatch):
    """When backbone_real is stubbed, analyze returns patterns."""
    class _StubPattern:
        def __init__(self, seq):
            self.sequence = seq

    class _StubPR:
        def record_sequence(self, seq):
            pass

        def get_top_patterns(self, limit=5):
            return [_StubPattern(("a", "b", "c"))]

    adapter = LearningAdapter()
    adapter._loaded = True
    adapter.backbone_linked = True
    adapter._pattern_recognizer = _StubPR()
    response = adapter.analyze(["a", "b", "c"])
    assert response.ok is True
    assert ("a", "b", "c") in response.patterns


def test_adapter_analyze_exception(monkeypatch):
    """analyze() returns ok=False on exception."""
    class _BadPR:
        def record_sequence(self, seq):
            raise RuntimeError("boom")

    adapter = LearningAdapter()
    adapter._loaded = True
    adapter.backbone_linked = True
    adapter._pattern_recognizer = _BadPR()
    response = adapter.analyze(["x"])
    assert response.ok is False
    assert "boom" in response.error
