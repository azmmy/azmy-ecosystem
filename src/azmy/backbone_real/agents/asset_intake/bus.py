"""SecureNegotiationBus — توقيع HMAC-SHA256 على رسائل JSON."""
from __future__ import annotations
import hashlib
import hmac
import json
import secrets
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable


@dataclass
class Envelope:
    action: str
    payload: dict[str, Any]
    id: str = field(default_factory=lambda: secrets.token_hex(8))
    ts: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    sig: str = ""

    def digest(self, secret: bytes) -> str:
        body = {"id": self.id, "action": self.action, "payload": self.payload, "ts": self.ts}
        material = json.dumps(body, sort_keys=True, default=str).encode("utf-8")
        return hmac.new(secret, material, hashlib.sha256).hexdigest()


class SecureNegotiationBus:
    MIN_SECRET = 16

    def __init__(self, secret: bytes):
        if not isinstance(secret, (bytes, bytearray)):
            raise TypeError("secret must be bytes")
        if len(secret) < self.MIN_SECRET:
            raise ValueError(f"secret must be >= {self.MIN_SECRET} bytes")
        self._secret = bytes(secret)
        self._handlers: dict[str, Callable[[Envelope], dict[str, Any]]] = {}

    def create(self, action: str, payload: dict[str, Any]) -> Envelope:
        env = Envelope(action=action, payload=payload)
        env.sig = env.digest(self._secret)
        return env

    def verify(self, env: Envelope) -> bool:
        return hmac.compare_digest(env.digest(self._secret), env.sig)

    def register(self, action: str, handler: Callable[[Envelope], dict[str, Any]]) -> None:
        self._handlers[action] = handler

    def dispatch(self, env: Envelope) -> dict[str, Any]:
        if not self.verify(env):
            return {"ok": False, "error": "invalid_signature", "reply_to": env.id}
        handler = self._handlers.get(env.action)
        if handler is None:
            return {"ok": False, "error": f"unknown_action:{env.action}", "reply_to": env.id}
        try:
            return handler(env)
        except Exception as exc:
            return {"ok": False, "error": f"internal:{type(exc).__name__}:{exc}", "reply_to": env.id}
