"""Unit + integration tests for azmy.messaging."""

from __future__ import annotations

import pytest

from azmy.messaging.contracts import MessageEnvelope
from azmy.messaging.secure_channel_adapter import SocketChannelEndpoint


class _FakeChannel:
    def __init__(self, ok: bool = True) -> None:
        self.sent: list[dict] = []
        self.incoming: list[dict] = []
        self._ok = ok

    def send_encrypted(self, sock, message):
        self.sent.append(dict(message))
        return self._ok

    def receive_encrypted(self, sock):
        if self.incoming:
            return self.incoming.pop(0)
        return None


class _FakeSocket:
    def __init__(self) -> None:
        self.closed = False

    def close(self) -> None:
        self.closed = True


def test_send_wraps_envelope() -> None:
    ch = _FakeChannel()
    ep = SocketChannelEndpoint(_FakeSocket(), ch)
    ok = ep.send(MessageEnvelope("alice", "bob", {"hi": 1}, "m-1"))
    assert ok is True
    assert ch.sent == [
        {
            "sender_id": "alice",
            "receiver_id": "bob",
            "payload": {"hi": 1},
            "message_id": "m-1",
        }
    ]


def test_send_without_message_id() -> None:
    ch = _FakeChannel()
    ep = SocketChannelEndpoint(_FakeSocket(), ch)
    assert ep.send(MessageEnvelope("a", "b", {"x": 2})) is True
    assert "message_id" not in ch.sent[0]


def test_receive_unwraps() -> None:
    ch = _FakeChannel()
    ch.incoming = [
        {"sender_id": "bob", "receiver_id": "alice", "payload": {"ok": True}}
    ]
    env = SocketChannelEndpoint(_FakeSocket(), ch).receive()
    assert env is not None
    assert env.sender_id == "bob"
    assert env.receiver_id == "alice"
    assert env.payload == {"ok": True}
    assert env.message_id is None


def test_receive_empty_returns_none() -> None:
    ep = SocketChannelEndpoint(_FakeSocket(), _FakeChannel())
    assert ep.receive() is None


def test_send_propagates_failure() -> None:
    ep = SocketChannelEndpoint(_FakeSocket(), _FakeChannel(ok=False))
    assert ep.send(MessageEnvelope("a", "b", {})) is False


def test_close_is_idempotent() -> None:
    sock = _FakeSocket()
    ep = SocketChannelEndpoint(sock, _FakeChannel())
    ep.close()
    ep.close()
    assert sock.closed is True


@pytest.mark.integration
def test_real_backbone_secure_channel_pair() -> None:
    try:
        from azmy.messaging.secure_channel_adapter import SecureChannelPair

        pair = SecureChannelPair(b"0" * 32)
    except (ImportError, OSError) as exc:
        pytest.skip(f"backbone secure channel unavailable: {exc}")

    try:
        env = MessageEnvelope("alice", "bob", {"hello": "world"}, "m-1")
        assert pair.a.send(env) is True
        got = pair.b.receive()
        assert got is not None
        assert got.sender_id == "alice"
        assert got.receiver_id == "bob"
        assert got.payload == {"hello": "world"}
        assert got.message_id == "m-1"
    finally:
        pair.close()
