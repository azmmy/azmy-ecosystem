"""AES Encryption for Contracts — v8.2 (Sovereign Tactical OS).

Uses pycryptodome AES-GCM (authenticated encryption).
Key derivation: PBKDF2-HMAC-SHA256 with random salt (200k iters).
Format: b'BACK' || salt(16) || nonce(12) || tag(16) || ciphertext.
"""
from __future__ import annotations
import os
from hashlib import pbkdf2_hmac


def _load_aes_backend():
    try:
        from Crypto.Cipher import AES
        from Crypto.Random import get_random_bytes
    except ImportError as exc:
        raise ImportError("Please install pycryptodome: pip install pycryptodome") from exc
    return AES, get_random_bytes

MAGIC = b"BACK"
SALT_LEN = 16
NONCE_LEN = 12
TAG_LEN = 16
PBKDF2_ITER = 200_000


def _derive_key(password: str, salt: bytes) -> bytes:
    return pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITER, dklen=32)


def encrypt_data(data: bytes, password: str) -> bytes:
    """Encrypt data with AES-GCM. Returns framed token."""
    salt = (_load_aes_backend()[1])(SALT_LEN)
    nonce = (_load_aes_backend()[1])(NONCE_LEN)
    key = _derive_key(password, salt)
    cipher = (_load_aes_backend()[0]).new(key, AES.MODE_GCM, nonce=nonce)
    ct, tag = cipher.encrypt_and_digest(data)
    return MAGIC + salt + nonce + tag + ct


def decrypt_data(token: bytes, password: str) -> bytes:
    """Decrypt framed AES-GCM token."""
    min_len = len(MAGIC) + SALT_LEN + NONCE_LEN + TAG_LEN
    if not token.startswith(MAGIC) or len(token) < min_len:
        raise ValueError("Invalid token format")
    offset = len(MAGIC)
    salt = token[offset:offset + SALT_LEN]; offset += SALT_LEN
    nonce = token[offset:offset + NONCE_LEN]; offset += NONCE_LEN
    tag = token[offset:offset + TAG_LEN]; offset += TAG_LEN
    ct = token[offset:]
    key = _derive_key(password, salt)
    cipher = (_load_aes_backend()[0]).new(key, AES.MODE_GCM, nonce=nonce)
    try:
        return cipher.decrypt_and_verify(ct, tag)
    except ValueError as e:
        raise ValueError("Authentication failed (wrong password or tampered)") from e


def encrypt_contract(contract_json: bytes, password: str) -> bytes:
    return encrypt_data(contract_json, password)


def decrypt_contract(token: bytes, password: str) -> bytes:
    return decrypt_data(token, password)
