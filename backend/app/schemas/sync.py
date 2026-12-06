from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, Field


class EncryptedBlobUpsert(BaseModel):
    """Opaque client-encrypted AES-256-GCM payload. Server never decrypts or inspects plaintext."""

    alg: str = Field(default="AES-256-GCM", pattern="^AES-256-GCM$")
    nonce_b64: str = Field(min_length=8, max_length=128)
    salt_b64: str = Field(default="", max_length=128)
    ciphertext_b64: str = Field(min_length=12, max_length=500_000)
    client_version: int = Field(default=1, ge=1)


class EncryptedBlobOut(BaseModel):
    id: str
    blob_key: str
    alg: str
    nonce_b64: str
    salt_b64: str
    ciphertext_b64: str
    client_version: int
    updated_at: datetime

    model_config = {"from_attributes": True}
