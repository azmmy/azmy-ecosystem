"""Isolation tests for BackboneResilienceBridge."""

from __future__ import annotations

import pytest
import pytest

backbone_multi_agent = pytest.importorskip(
    "backbone_agents.multi_agent",
    reason="backbone_agents is not installed in CI runner environment",
)
MessageSanitizer = backbone_multi_agent.MessageSanitizer

from azmy.backbone_resilience import BackboneResilienceBridge


class FakeClock:
    def __init__(self, start: float = 100.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now


def test_success_records_event_and_keeps_closed_state() -> None:
    bridge = BackboneResilienceBridge(failure_threshold=2, reset_after=10.0)
    out = bridge.execute("llm_primary", lambda: "ok")
    assert out == "ok"
    assert bridge.state("llm_primary") == "closed"
    kinds = [ev.kind for ev in bridge.events()]
    assert kinds == ["channel_success"]


def test_failures_open_circuit_and_reset_after_clock_advance() -> None:
    clock = FakeClock(start=10.0)
    bridge = BackboneResilienceBridge(
        failure_threshold=2,
        reset_after=30.0,
        clock=clock,
    )

    def boom() -> None:
        raise ValueError("upstream down")

    for _ in range(2):
        with pytest.raises(ValueError, match="upstream down"):
            bridge.execute("adapter_a", boom)

    assert bridge.state("adapter_a") == "open"

    with pytest.raises(RuntimeError, match="Circuit open for channel: adapter_a"):
        bridge.execute("adapter_a", lambda: "never")

    clock.now += 31.0
    assert bridge.execute("adapter_a", lambda: "recovered") == "recovered"
    assert bridge.state("adapter_a") == "closed"
    kinds = [ev.kind for ev in bridge.events()]
    assert kinds == [
        "channel_failure",
        "channel_failure",
        "circuit_blocked",
        "channel_success",
    ]


def test_optional_sanitizer_rejects_invalid_payload_without_tripping_breaker() -> None:
    sanitizer = MessageSanitizer(schema={"prompt": str})
    bridge = BackboneResilienceBridge(
        failure_threshold=1,
        reset_after=30.0,
        sanitizer=sanitizer,
    )

    with pytest.raises(ValueError, match="Payload failed sanitizer checks"):
        bridge.execute(
            "llm_primary",
            lambda data: data,
            payload={"prompt": 123},
            validate_payload=True,
        )

    assert bridge.state("llm_primary") == "closed"
    assert [ev.kind for ev in bridge.events()] == ["message_rejected"]


def test_optional_sanitizer_rejects_extra_field() -> None:
    sanitizer = MessageSanitizer(schema={"prompt": str})
    bridge = BackboneResilienceBridge(
        failure_threshold=1,
        reset_after=30.0,
        sanitizer=sanitizer,
    )

    with pytest.raises(ValueError, match="extra: field not allowed"):
        bridge.execute(
            "llm_primary",
            lambda data: data["prompt"],
            payload={"prompt": "مرحبا", "extra": "ignored"},
            validate_payload=True,
            apply_sanitize=True,
        )

    assert bridge.state("llm_primary") == "closed"
    assert [ev.kind for ev in bridge.events()] == ["message_rejected"]


def test_optional_sanitizer_passes_clean_payload() -> None:
    sanitizer = MessageSanitizer(schema={"prompt": str})
    bridge = BackboneResilienceBridge(sanitizer=sanitizer)

    seen = bridge.execute(
        "llm_primary",
        lambda data: data["prompt"],
        payload={"prompt": "مرحبا"},
        validate_payload=True,
        apply_sanitize=True,
    )

    assert seen == "مرحبا"
    assert [ev.kind for ev in bridge.events()] == ["channel_success"]
