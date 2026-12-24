"""Thin resilience bridge over backbone_agents.multi_agent."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from backbone_agents.multi_agent import (
    CircuitBreaker,
    EventLog,
    MessageRejected,
    MessageSanitizer,
)


class BackboneResilienceBridge:
    """Wrap CircuitBreaker, EventLog, and optional MessageSanitizer."""

    def __init__(
        self,
        *,
        failure_threshold: int = 3,
        reset_after: float = 30.0,
        max_events: int = 10000,
        clock: Callable[[], float] | None = None,
        sanitizer: MessageSanitizer | None = None,
    ) -> None:
        cb_kwargs: dict[str, Any] = {
            "failure_threshold": failure_threshold,
            "reset_after": reset_after,
        }
        if clock is not None:
            cb_kwargs["clock"] = clock
        self.breaker = CircuitBreaker(**cb_kwargs)
        self.event_log = EventLog(max_events=max_events)
        self.sanitizer = sanitizer

    def state(self, channel: str) -> str:
        return self.breaker.state(channel)

    def sanitize_payload(
        self,
        channel: str,
        payload: Any,
        *,
        apply_sanitize: bool = False,
    ) -> Any:
        if self.sanitizer is None:
            return payload

        issues = self.sanitizer.check(payload)
        if issues:
            self.event_log.record(
                "message_rejected",
                channel=channel,
                issue_count=len(issues),
            )
            raise ValueError(f"Payload failed sanitizer checks: {', '.join(issues)}")

        if apply_sanitize:
            try:
                return self.sanitizer.sanitize(payload)
            except MessageRejected as exc:
                self.event_log.record(
                    "message_rejected",
                    channel=channel,
                    issue_count=1,
                )
                raise ValueError(f"Payload rejected by sanitizer: {exc}") from exc

        return payload

    def execute(
        self,
        channel: str,
        fn: Callable[[Any], Any] | Callable[[], Any],
        *,
        payload: Any = None,
        validate_payload: bool = False,
        apply_sanitize: bool = False,
    ) -> Any:
        if validate_payload or payload is not None:
            sanitized = self.sanitize_payload(
                channel,
                payload,
                apply_sanitize=apply_sanitize,
            )
        else:
            sanitized = None

        if not self.breaker.allow(channel):
            current_state = self.breaker.state(channel)
            self.event_log.record(
                "circuit_blocked", channel=channel, state=current_state
            )
            raise RuntimeError(f"Circuit open for channel: {channel}")

        try:
            result = fn(sanitized) if validate_payload else fn()
        except Exception as exc:
            self.breaker.record_failure(channel)
            self.event_log.record(
                "channel_failure",
                channel=channel,
                state=self.breaker.state(channel),
                error_type=type(exc).__name__,
            )
            raise

        self.breaker.record_success(channel)
        self.event_log.record(
            "channel_success",
            channel=channel,
            state=self.breaker.state(channel),
        )
        return result

    def events(self, kind: str | None = None) -> list[Any]:
        return list(self.event_log.events(kind=kind))
