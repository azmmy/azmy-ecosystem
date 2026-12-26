"""Verify signatures of generated code files — v8.2."""
from __future__ import annotations
import base64
from pathlib import Path


def verify_code(file_path: Path, signature_b64: str, public_key_b64: str) -> bool:
    """Verify signature of a code file against a public key."""
    try:
        try:
            from purecrypt.eddsa import Ed25519PublicKey
        except ImportError as exc:
            raise ImportError("Please install purecrypt: pip install purecrypt") from exc
        pub = Ed25519PublicKey.from_public_bytes(base64.b64decode(public_key_b64))
        payload = file_path.read_bytes()
        signature = base64.b64decode(signature_b64)
        pub.verify(signature, payload)
        return True
    except Exception:
        return False
