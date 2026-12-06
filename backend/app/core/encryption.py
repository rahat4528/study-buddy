"""
Authenticated encryption at rest for student journal entries.

Uses Fernet (AES-128-CBC + HMAC-SHA256) from the cryptography library so
raw journal text is NEVER persisted in plaintext in the database.
"""
from __future__ import annotations

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings


def _get_fernet() -> Fernet:
    return Fernet(get_settings().resolved_fernet_key())


def encrypt_journal_text(plaintext: str) -> str:
    token = _get_fernet().encrypt(plaintext.encode("utf-8"))
    return token.decode("utf-8")


def decrypt_journal_text(ciphertext: str) -> str:
    try:
        data = _get_fernet().decrypt(ciphertext.encode("utf-8"))
        return data.decode("utf-8")
    except InvalidToken as exc:
        raise ValueError("Unable to decrypt journal entry with configured key") from exc


encrypt_text = encrypt_journal_text
decrypt_text = decrypt_journal_text
