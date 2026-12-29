"""Tests for Phase 2-b lazy Audit, Signing, and Zeroize APIs."""

import pytest


def test_audit_lazy_exports() -> None:
    import azmy.audit as audit

    for sym in ("AuditLedger", "MerkleTree", "verify_merkle_proof"):
        assert hasattr(audit, sym)


def test_signing_lazy_exports() -> None:
    import azmy.signing as signing

    for sym in ("sign_code", "verify_code"):
        assert hasattr(signing, sym)


def test_zeroize_lazy_exports() -> None:
    import azmy.zeroize as zeroize

    for sym in ("SecureEraseResult", "secure_erase"):
        assert hasattr(zeroize, sym)


def test_unknown_attr_raises() -> None:
    import azmy.audit as audit
    import azmy.signing as signing
    import azmy.zeroize as zeroize

    with pytest.raises(AttributeError):
        _ = audit.DoesNotExist
    with pytest.raises(AttributeError):
        _ = signing.DoesNotExist
    with pytest.raises(AttributeError):
        _ = zeroize.DoesNotExist
