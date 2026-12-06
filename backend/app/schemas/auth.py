from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    """Optional cloud-sync registration. Note: religious self-confirmation is local-only and NEVER sent to server."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(default="Student", min_length=1, max_length=120)
    language: str = Field(default="en", pattern="^(en|bn|ar|ur)$")
    education_level: str = Field(default="university", max_length=64)
    country_code: str = Field(default="BD", min_length=2, max_length=8)
    wellbeing_disclaimer_accepted: bool = True


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=10)


class LogoutRequest(BaseModel):
    refresh_token: str | None = None


class UserOut(BaseModel):
    id: str
    email: EmailStr
    role: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserOut
