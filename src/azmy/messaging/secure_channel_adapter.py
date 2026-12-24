"""Socket-backed messaging using backbone_agents.distributed.SecureChannel.

Honest naming: SecureChannel signs (not encrypts). See contracts.py.
"""

from __future__ import annotations

import importlib
import socket
from typing import Any

from .contracts import MessageEnvelope


def _load_secure_channel():
    mod = importlib.import_module("backbone_agents.distributed.secure_channel")
    return mod.SecureChannel


class SocketChannelEndpoint:
    """One end of a socketpair wrapped by backbone SecureChannel."""

    def __init__(self, sock: socket.socket, channel: Any) -> None:
        self._sock = sock
        self._channel = channel

    def send(self, envelope: MessageEnvelope) -> bool:
        wire: dict[str, Any] = {
            "sender_id": envelope.sender_id,
            "receiver_id": envelope.receiver_id,
            "payload": dict(envelope.payload),
        }
        if envelope.message_id:
            wire["message_id"] = envelope.message_id
        return bool(self._channel.send_encrypted(self._sock, wire))

    def receive(self) -> MessageEnvelope | None:
        msg = self._channel.receive_encrypted(self._sock)
        if msg is None:
            return None
        return MessageEnvelope(
            sender_id=str(msg.get("sender_id", "")),
            receiver_id=str(msg.get("receiver_id", "")),
            payload=dict(msg.get("payload", {})),
            message_id=msg.get("message_id"),
        )

    def close(self) -> None:
        try:
            self._sock.close()
        except OSError:
            pass


class SecureChannelPair:
    """In-memory socketpair with two endpoints sharing the same secret."""

    def __init__(
        self,
        shared_secret: bytes,
        timeout: float | None = 2.0,
    ) -> None:
        SecureChannel = _load_secure_channel()
        sock_a, sock_b = socket.socketpair()
        if timeout is not None:
            sock_a.settimeout(timeout)
            sock_b.settimeout(timeout)
        self.a = SocketChannelEndpoint(sock_a, SecureChannel(shared_secret))
        self.b = SocketChannelEndpoint(sock_b, SecureChannel(shared_secret))

    def close(self) -> None:
        self.a.close()
        self.b.close()

    def __enter__(self) -> SecureChannelPair:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
