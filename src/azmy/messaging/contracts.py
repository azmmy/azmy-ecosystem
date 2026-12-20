"""Contracts for messaging over backbone SecureChannel.

Note: SecureChannel signs messages (HMAC-style) but does NOT encrypt
their content. Do not treat this as confidentiality — only integrity
and authenticity.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass(frozen=True)
class MessageEnvelope:
    sender_id: str
    receiver_id: str
    payload: dict[str, Any] = field(default_factory=dict)
    message_id: str | None = None


class MessageChannel(Protocol):
    def send(self, envelope: MessageEnvelope) -> bool: ...
    def receive(self) -> MessageEnvelope | None: ...
    def close(self) -> None: ...
