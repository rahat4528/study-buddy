from __future__ import annotations

import base64
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import EncryptedBlob, User
from app.schemas.sync import EncryptedBlobOut, EncryptedBlobUpsert

router = APIRouter(prefix="/sync", tags=["Opt-In Encrypted Sync"])


def _validate_b64(val: str, field: str) -> None:
    try:
        base64.b64decode(val.encode("ascii"), validate=True)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"{field} must be valid base64-encoded ciphertext.",
        ) from exc


@router.get("/blobs", response_model=list[EncryptedBlobOut])
def list_encrypted_blobs(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(EncryptedBlob).filter_by(user_id=user.id).order_by(EncryptedBlob.blob_key.asc()).all()
    return [EncryptedBlobOut.model_validate(r) for r in rows]


@router.put("/blobs/{blob_key}", response_model=EncryptedBlobOut)
def upsert_encrypted_blob(
    blob_key: str,
    payload: EncryptedBlobUpsert,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _validate_b64(payload.nonce_b64, "nonce_b64")
    _validate_b64(payload.ciphertext_b64, "ciphertext_b64")
    if payload.salt_b64:
        _validate_b64(payload.salt_b64, "salt_b64")

    row = db.query(EncryptedBlob).filter_by(user_id=user.id, blob_key=blob_key).first()
    if row:
        row.alg = payload.alg
        row.nonce_b64 = payload.nonce_b64
        row.salt_b64 = payload.salt_b64
        row.ciphertext_b64 = payload.ciphertext_b64
        row.client_version = payload.client_version
    else:
        row = EncryptedBlob(
            user_id=user.id,
            blob_key=blob_key,
            alg=payload.alg,
            nonce_b64=payload.nonce_b64,
            salt_b64=payload.salt_b64,
            ciphertext_b64=payload.ciphertext_b64,
            client_version=payload.client_version,
        )
        db.add(row)
    db.commit()
    db.refresh(row)
    return EncryptedBlobOut.model_validate(row)


@router.delete("/blobs/{blob_key}")
def delete_encrypted_blob(blob_key: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.query(EncryptedBlob).filter_by(user_id=user.id, blob_key=blob_key).first()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Encrypted blob not found")
    db.delete(row)
    db.commit()
    return {"deleted": True}
