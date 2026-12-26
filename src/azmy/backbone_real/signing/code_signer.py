"""Sign generated code files (raw bytes) — v8.2."""
from __future__ import annotations
import base64
from pathlib import Path


def sign_code(file_path: Path, private_key_b64: str) -> str:
    """Sign raw bytes of a code file. Returns base64 signature."""
    try:
        from purecrypt.eddsa import Ed25519PrivateKey
    except ImportError as exc:
        raise ImportError("Please install purecrypt: pip install purecrypt") from exc
    priv = Ed25519PrivateKey.from_seed(base64.b64decode(private_key_b64))
    payload = file_path.read_bytes()
    signature = priv.sign(payload)
    return base64.b64encode(signature).decode("utf-8")
