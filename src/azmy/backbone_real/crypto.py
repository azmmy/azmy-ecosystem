"""Cryptographic Contract Integrity — v8.0 (Sovereign Tactical OS).

Ed25519 signing + verification using `purecrypt` (Pure Python).
"""
from __future__ import annotations
import base64
import json
from pathlib import Path


def _load_purecrypt_eddsa():
    try:
        from purecrypt.eddsa import Ed25519PrivateKey, Ed25519PublicKey
    except ImportError as exc:
        raise ImportError("Please install purecrypt: pip install purecrypt") from exc
    return Ed25519PrivateKey, Ed25519PublicKey

def generate_keypair() -> tuple[str, str]:
    """Generate Ed25519 keypair (base64-encoded)."""
    priv = (_load_purecrypt_eddsa()[0]).generate()
    pub = priv.public_key()
    return (
        base64.b64encode(priv.private_bytes()).decode("utf-8"),
        base64.b64encode(pub.public_bytes()).decode("utf-8"),
    )


def _normalize(contract: dict) -> bytes:
    """Remove signature, serialize deterministically."""
    contract_copy = {k: v for k, v in contract.items() if k != "signature"}
    return json.dumps(contract_copy, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def sign_contract(contract: dict, private_key_b64: str) -> str:
    """Sign a contract (excluding signature field)."""
    priv = (_load_purecrypt_eddsa()[0]).from_seed(base64.b64decode(private_key_b64))
    payload = _normalize(contract)
    signature = priv.sign(payload)
    return base64.b64encode(signature).decode("utf-8")


def verify_contract(contract: dict, signature_b64: str, public_key_b64: str) -> bool:
    """Verify a contract's signature."""
    try:
        from purecrypt.eddsa import Ed25519PublicKey
        pub = (_load_purecrypt_eddsa()[1]).from_public_bytes(base64.b64decode(public_key_b64))
        payload = _normalize(contract)
        signature = base64.b64decode(signature_b64)
        pub.verify(signature, payload)
        return True
    except Exception:
        return False


def sign_file(contract_path: Path, private_key_b64: str) -> Path:
    """Sign a contract file in-place."""
    data = json.loads(contract_path.read_text(encoding="utf-8"))
    sig = sign_contract(data, private_key_b64)
    data["signature"] = sig
    contract_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return contract_path


def verify_file(contract_path: Path, public_key_b64: str) -> tuple[bool, str]:
    """Verify a signed contract file."""
    if not contract_path.is_file():
        return False, f"ملف غير موجود: {contract_path}"
    data = json.loads(contract_path.read_text(encoding="utf-8"))
    sig = data.get("signature")
    if not sig:
        return False, "العقد غير موقّع (signature مفقود)"
    if verify_contract(data, sig, public_key_b64):
        return True, "التوقيع صالح"
    return False, "التوقيع غير صالح (تلاعب محتمل)"
