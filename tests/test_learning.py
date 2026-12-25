"""Tests for azmy.learning — wrapper over backbone_agents.learning."""

from __future__ import annotations

from azmy.learning import LearningAdapter


def test_adapter_import():
    assert LearningAdapter is not None


def test_adapter_init():
    adapter = LearningAdapter()
    assert adapter.backbone_linked is False
    assert adapter._loaded is False


def test_adapter_lazy_load():
    adapter = LearningAdapter()
    adapter._lazy_load()
    assert adapter._loaded is True


def test_adapter_status():
    adapter = LearningAdapter()
    status = adapter.status()
    assert isinstance(status.available, bool)
    assert status.mode in ("backbone_local", "fallback")


def test_adapter_analyze_without_backbone():
    adapter = LearningAdapter()
    response = adapter.analyze(["a", "b", "c"])
    assert isinstance(response.ok, bool)


def test_adapter_analyze_with_backbone():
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


def test_adapter_analyze_exception():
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
