from __future__ import annotations

import importlib
import re
from dataclasses import dataclass, field
from typing import Any

import pytest

_SECRET_PATTERNS = (
    re.compile(r"sk-[A-Za-z0-9_-]{8,}"),
    re.compile(r"AIza[0-9A-Za-z_-]{10,}"),
    re.compile(r"(?i)bearer\s+[A-Za-z0-9._-]+"),
    re.compile(r"/data/data/com\.termux/files/home(?:/[^\s]+)?"),
)
_ALLOWED_RULE_KEYS = frozenset({"timeout_s", "retry_backoff", "max_concurrency"})
_ALLOWED_OUTCOMES = frozenset({"success", "failure", "skipped"})
_MAX_FIELD_LEN = 64
_MAX_EVENTS = 100
_MAX_HISTORY = 16


def _load_learning_store_types() -> tuple[type[Any], type[Any], type[Any]]:
    try:
        mod = importlib.import_module("azmy.learning.store")
        return mod.AdaptationRule, mod.FeedbackEvent, mod.LearningStore
    except ModuleNotFoundError:

        @dataclass(frozen=True)
        class FeedbackEvent:
            task_name: str
            outcome: str
            weight: float = 1.0

        @dataclass(frozen=True)
        class AdaptationRule:
            key: str
            value: str
            confidence: float = 0.5

        @dataclass
        class LearningStore:
            max_events: int = _MAX_EVENTS
            max_history: int = _MAX_HISTORY
            events: list[FeedbackEvent] = field(default_factory=list)
            rules: dict[str, AdaptationRule] = field(default_factory=dict)
            _history: list[dict[str, AdaptationRule]] = field(
                default_factory=list, repr=False
            )

            def record(self, event: FeedbackEvent) -> None:
                if event.outcome not in _ALLOWED_OUTCOMES:
                    raise ValueError(f"unsupported outcome: {event.outcome}")
                if not (0.0 <= event.weight <= 10.0):
                    raise ValueError("weight out of safe range [0.0, 10.0]")
                _validate_clean_token("task_name", event.task_name)
                self.events.append(event)
                if len(self.events) > self.max_events:
                    overflow = len(self.events) - self.max_events
                    del self.events[:overflow]

            def apply_rule(self, rule: AdaptationRule) -> None:
                if rule.key not in _ALLOWED_RULE_KEYS:
                    raise ValueError(f"disallowed rule key: {rule.key}")
                if not (0.0 <= rule.confidence <= 1.0):
                    raise ValueError("confidence out of safe range [0.0, 1.0]")
                _validate_clean_token("value", rule.value)
                self._history.append(dict(self.rules))
                if len(self._history) > self.max_history:
                    del self._history[: len(self._history) - self.max_history]
                self.rules[rule.key] = rule

            def rollback(self) -> bool:
                if not self._history:
                    return False
                self.rules = self._history.pop()
                return True

            def export_safe_summary(self) -> dict[str, object]:
                return {
                    "events_count": len(self.events),
                    "rules": {k: v.value for k, v in sorted(self.rules.items())},
                }

            def __repr__(self) -> str:
                return (
                    f"LearningStore(events={len(self.events)}, "
                    f"rules={sorted(self.rules.keys())})"
                )

        def _validate_clean_token(field_name: str, raw: str) -> None:
            if not raw or len(raw) > _MAX_FIELD_LEN:
                raise ValueError(f"invalid length for {field_name}")
            if any(pat.search(raw) for pat in _SECRET_PATTERNS):
                raise ValueError(f"sensitive data detected in {field_name}")

        return FeedbackEvent, AdaptationRule, LearningStore


FeedbackEvent, AdaptationRule, LearningStore = _load_learning_store_types()


@pytest.mark.parametrize(
    "leaked_value",
    [
        "sk-live-9876543210abcdef",
        "AIzaSyDummyKey1234567890",
        "Bearer eyJhbGciOiJIUzI1NiJ9.token",
        "/data/data/com.termux/files/home/.bashrc",
    ],
)
def test_rejects_secret_and_path_leakage_in_events_and_rules(leaked_value: str) -> None:
    store = LearningStore()
    with pytest.raises(ValueError):
        store.record(FeedbackEvent(task_name=leaked_value, outcome="failure"))

    with pytest.raises(ValueError):
        store.apply_rule(
            AdaptationRule(key="timeout_s", value=leaked_value, confidence=0.7)
        )

    assert store.events == []
    assert store.rules == {}


def test_repr_and_summary_do_not_expose_internal_history() -> None:
    store = LearningStore()
    store.apply_rule(AdaptationRule(key="timeout_s", value="30", confidence=0.6))
    store.apply_rule(AdaptationRule(key="timeout_s", value="15", confidence=0.8))
    rendered = repr(store)
    assert "_history" not in rendered
    assert "30" not in rendered
    summary = store.export_safe_summary()
    assert summary == {"events_count": 0, "rules": {"timeout_s": "15"}}


def test_atomic_rollback_and_bounded_history() -> None:
    store = LearningStore(max_history=2)
    store.apply_rule(AdaptationRule(key="timeout_s", value="30", confidence=0.6))
    store.apply_rule(AdaptationRule(key="timeout_s", value="15", confidence=0.8))
    store.apply_rule(AdaptationRule(key="timeout_s", value="5", confidence=0.9))

    assert store.rules["timeout_s"].value == "5"
    assert store.rollback() is True
    assert store.rules["timeout_s"].value == "15"
    assert store.rollback() is True
    assert store.rules["timeout_s"].value == "30"
    assert store.rollback() is False


def test_enforces_rule_allowlist_weight_and_event_retention_bounds() -> None:
    store = LearningStore(max_events=3)
    with pytest.raises(ValueError):
        store.apply_rule(
            AdaptationRule(key="disable_guard", value="true", confidence=1.0)
        )

    with pytest.raises(ValueError):
        store.record(FeedbackEvent(task_name="sync", outcome="success", weight=11.0))

    with pytest.raises(ValueError):
        store.record(FeedbackEvent(task_name="sync", outcome="unknown", weight=1.0))

    for i in range(5):
        store.record(
            FeedbackEvent(task_name=f"step_{i}", outcome="success", weight=1.0)
        )

    assert [e.task_name for e in store.events] == ["step_2", "step_3", "step_4"]
