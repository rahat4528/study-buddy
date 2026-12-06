from __future__ import annotations

from datetime import datetime, timezone
import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models import Profile, RefreshToken, User
from app.schemas.auth import LoginRequest, LogoutRequest, RefreshRequest, RegisterRequest, TokenResponse, UserOut

router = APIRouter(prefix="/auth", tags=["Auth"])


def _issue_token_pair(db: Session, user: User) -> TokenResponse:
    access = create_access_token(user.id, user.role)
    refresh, jti, expires_at = create_refresh_token(user.id, user.role)
    db.add(RefreshToken(user_id=user.id, jti=jti, expires_at=expires_at, revoked=False))
    db.commit()
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        user=UserOut.model_validate(user),
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    if not payload.self_confirmed_muslim_student:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Self-confirmation is required during onboarding.",
        )
    email = payload.email.lower().strip()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists")

    user = User(email=email, password_hash=hash_password(payload.password), role="student")
    db.add(user)
    db.flush()

    profile = Profile(
        user_id=user.id,
        display_name=payload.display_name.strip(),
        self_confirmed_muslim_student=True,
        language=payload.language,
        translation_lang="en" if payload.language == "ar" else payload.language,
        education_level=payload.education_level,
        country_code=payload.country_code.upper(),
        wellbeing_disclaimer_accepted=payload.wellbeing_disclaimer_accepted,
    )
    db.add(profile)
    db.commit()
    db.refresh(user)
    return _issue_token_pair(db, user)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    user = db.query(User).filter(User.email == email, User.is_active.is_(True)).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    return _issue_token_pair(db, user)


@router.post("/refresh", response_model=TokenResponse)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        claims = decode_token(payload.refresh_token)
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired refresh token") from exc

    if claims.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type")

    token_row = db.query(RefreshToken).filter_by(jti=claims.get("jti"), revoked=False).first()
    if not token_row:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token has been revoked")

    exp = token_row.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token expired")

    user = db.query(User).filter(User.id == token_row.user_id, User.is_active.is_(True)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User inactive")

    # Rotate refresh token
    token_row.revoked = True
    db.commit()
    return _issue_token_pair(db, user)


@router.post("/logout")
def logout(payload: LogoutRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if payload.refresh_token:
        try:
            claims = decode_token(payload.refresh_token)
            row = db.query(RefreshToken).filter_by(jti=claims.get("jti"), user_id=user.id).first()
            if row:
                row.revoked = True
        except jwt.PyJWTError:
            pass
    else:
        db.query(RefreshToken).filter_by(user_id=user.id, revoked=False).update({"revoked": True})
    db.commit()
    return {"logged_out": True}


@router.get("/me", response_model=UserOut)
def get_me(user: User = Depends(get_current_user)):
    return UserOut.model_validate(user)
