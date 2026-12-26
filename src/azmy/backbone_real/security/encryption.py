import base64
import hashlib
import json
import secrets
from typing import Any, Dict, Tuple


def _xor_cipher(data: bytes, key: bytes) -> bytes:
    stream = hashlib.shake_256(key).digest(len(data))
    return bytes(b ^ k for b, k in zip(data, stream))


class EncryptedAgentMemory:
    def __init__(self, master_key: str | None = None) -> None:
        self._master_key = (master_key or secrets.token_hex(32)).encode("utf-8")
        self._store: Dict[str, Tuple[int, str, bytes]] = {}

    def store(self, key: str, value: Any, sensitivity_level: int = 1) -> None:
        if sensitivity_level not in (1, 2, 3):
            raise ValueError("sensitivity_level must be 1, 2, or 3")
        raw = json.dumps(value, ensure_ascii=False).encode("utf-8")
        item_key = secrets.token_bytes(32) if sensitivity_level == 2 else self._master_key
        cipher_bytes = _xor_cipher(raw, item_key)
        token = base64.b64encode(cipher_bytes).decode("ascii")
        key_material = item_key if sensitivity_level == 2 else b""
        self._store[key] = (sensitivity_level, token, key_material)

    def retrieve(self, key: str, consume_if_ephemeral: bool = True) -> Any:
        if key not in self._store:
            raise KeyError(f"Key {key} not found")
        level, token, key_material = self._store[key]
        cipher_bytes = base64.b64decode(token.encode("ascii"))
        dec_key = key_material if level == 2 else self._master_key
        raw = _xor_cipher(cipher_bytes, dec_key)
        if level == 2 and consume_if_ephemeral:
            del self._store[key]
        return json.loads(raw.decode("utf-8"))

    def has_key(self, key: str) -> bool:
        return key in self._store
