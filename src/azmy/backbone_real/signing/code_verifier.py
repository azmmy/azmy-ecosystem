"""Verify signatures of generated code files — v8.2."""
from __future__ import annotations
import base64
from pathlib import Path
from purecrypt.eddsa import Ed25519PublicKey


def verify_code(file_path: Path, signature_b64: str, public_key_b64: str) -> bool:
    """Verify signature of a code file against a public key."""
    try:
        pub = Ed25519PublicKey.from_public_bytes(base64.b64decode(public_key_b64))
        payload = file_path.read_bytes()
        signature = base64.b64decode(signature_b64)
        pub.verify(signature, payload)
        return True
    except Exception:
        return False
