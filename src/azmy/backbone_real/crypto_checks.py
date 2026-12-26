"""Linter checks for cryptographic integrity — v8.0.

Checks:
- check_contract_signed: contract has a 'signature' field.
- check_signature_valid: signature is valid (requires BACKBONE_PUBLIC_KEY).
"""
from __future__ import annotations
import os


def check_contract_signed(project: dict) -> tuple[bool, str]:
    """Ensure the contract has a signature field."""
    sig = project.get("signature")
    if not sig:
        return False, "العقد غير موقّع (signature مفقود)"
    return True, f"موقّع ({len(sig)} حرف base64)"


def check_signature_valid(project: dict) -> tuple[bool, str]:
    """Ensure the signature is valid (requires BACKBONE_PUBLIC_KEY)."""
    pub = os.getenv("BACKBONE_PUBLIC_KEY")
    if not pub:
        return True, "تخطي (BACKBONE_PUBLIC_KEY غير مضبوط)"
    from .crypto import verify_contract
    sig = project.get("signature")
    if not sig:
        return False, "لا توجد توقيع للتحقق"
    if verify_contract(project, sig, pub):
        return True, "التوقيع صالح"
    return False, "التوقيع غير صالح (تلاعب محتمل)"
