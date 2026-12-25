"""End-to-end tests for AZMYPipeline with isolated stubs."""

from __future__ import annotations

from dataclasses import dataclass

from azmy.orchestrator.pipeline import (
    AZMYPipeline,
    PipelineRequest,
    PipelineResult,
)


@dataclass(frozen=True)
class _FakeStatus:
    available: bool
    mode: str
    reason: str | None = None


@dataclass(frozen=True)
class _FakeResponse:
    ok: bool
    patterns: list[tuple[str, ...]]
    error: str | None = None


class _FakeLearning:
    def __init__(self, *, available: bool = True, fail_analyze: bool = False) -> None:
        self._available = available
        self._fail_analyze = fail_analyze

    def status(self) -> _FakeStatus:
        return _FakeStatus(
            available=self._available,
            mode="backbone_local" if self._available else "fallback",
            reason=None if self._available else "stub_unavailable",
        )

    def analyze(self, sequence: list[str]) -> _FakeResponse:
        if self._fail_analyze:
            return _FakeResponse(ok=False, patterns=[], error="analyze_failed")
        return _FakeResponse(ok=True, patterns=[tuple(sequence)])


class _FakeOrchestrator:
    def __init__(self, *, ok: bool = True, boom: bool = False) -> None:
        self._ok = ok
        self._boom = boom
        self.seen_tasks: list[str] = []

    def process(self, task: str) -> dict[str, object]:
        if self._boom:
            raise RuntimeError("orchestrator_boom")
        self.seen_tasks.append(task)
        return {"success": self._ok, "task": task}


def test_pipeline_happy_path() -> None:
    orch = _FakeOrchestrator(ok=True)
    pipeline = AZMYPipeline(
        capabilities_fn=lambda: {"modules": 13, "wrapped": 6},
        learning_adapter=_FakeLearning(available=True),
        orchestrator=orch,
    )
    result = pipeline.run(PipelineRequest(task="audit", sequence=["a", "b"]))

    assert isinstance(result, PipelineResult)
    assert result.ok is True
    assert result.capabilities == {"modules": 13, "wrapped": 6}
    assert result.learning_status["mode"] == "backbone_local"
    assert result.patterns == [("a", "b")]
    assert result.warnings == ()
    assert orch.seen_tasks == ["audit"]


def test_pipeline_skips_learning_and_empty_sequence() -> None:
    pipeline = AZMYPipeline(
        capabilities_fn=lambda: {"modules": 13},
        learning_adapter=_FakeLearning(available=False),
        orchestrator=_FakeOrchestrator(ok=True),
    )
    res_skip = pipeline.run(PipelineRequest(task="ping", run_learning=False))
    assert res_skip.ok is True
    assert res_skip.learning_status == {"available": False, "mode": "skipped"}
    assert res_skip.patterns == []

    res_empty_seq = pipeline.run(PipelineRequest(task="ping", sequence=()))
    assert res_empty_seq.patterns == []
    assert res_empty_seq.warnings == ()


def test_pipeline_degrades_on_learning_warning_and_orchestrator_failure() -> None:
    pipeline = AZMYPipeline(
        capabilities_fn=lambda: (_ for _ in ()).throw(RuntimeError("no_caps")),
        learning_adapter=_FakeLearning(available=False, fail_analyze=True),
        orchestrator=_FakeOrchestrator(boom=True),
    )
    result = pipeline.run(PipelineRequest(task="fail", sequence=["x"]))

    assert result.ok is False
    assert result.capabilities == {"available": False}
    assert result.orchestrator_result is None
    assert any(w.startswith("capabilities_unavailable:") for w in result.warnings)
    assert any(w.startswith("learning_analyze_warning:") for w in result.warnings)
    assert any(w.startswith("orchestrator_error:") for w in result.warnings)
