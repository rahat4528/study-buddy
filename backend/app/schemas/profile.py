from __future__ import annotations

from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field


class ProfileOut(BaseModel):
    id: str
    user_id: str
    display_name: str
    self_confirmed_muslim_student: bool
    language: str
    translation_lang: str
    education_level: str
    daily_study_hours_goal: float
    country_code: str
    prayer_method: str
    prayer_madhab: str
    ramadan_mode: bool
    notifications_enabled: bool
    wellbeing_disclaimer_accepted: bool
    niyyah_statement: str
    why_i_study: str
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProfileUpdateRequest(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=120)
    self_confirmed_muslim_student: bool | None = None
    language: str | None = Field(default=None, pattern="^(en|bn|ar|ur)$")
    translation_lang: str | None = Field(default=None, pattern="^(en|bn|ur)$")
    education_level: str | None = Field(default=None, max_length=64)
    daily_study_hours_goal: float | None = Field(default=None, ge=0.5, le=16.0)
    country_code: str | None = Field(default=None, min_length=2, max_length=8)
    prayer_method: str | None = Field(default=None, max_length=64)
    prayer_madhab: str | None = Field(default=None, pattern="^(shafi|hanafi)$")
    ramadan_mode: bool | None = None
    notifications_enabled: bool | None = None
    wellbeing_disclaimer_accepted: bool | None = None
    niyyah_statement: str | None = Field(default=None, max_length=1000)
    why_i_study: str | None = Field(default=None, max_length=1000)


class AccountExportResponse(BaseModel):
    exported_at: datetime
    user: dict[str, Any]
    profile: dict[str, Any] | None
    subjects: list[dict[str, Any]]
    topics: list[dict[str, Any]]
    exams: list[dict[str, Any]]
    plan_items: list[dict[str, Any]]
    study_sessions: list[dict[str, Any]]
    mood_checkins: list[dict[str, Any]]
    journal_entries: list[dict[str, Any]]
    encrypted_blobs: list[dict[str, Any]]
    favorites: list[dict[str, Any]]
    weekly_reflections: list[dict[str, Any]]
    badges: list[dict[str, Any]]


class DeleteAccountResponse(BaseModel):
    deleted: bool
    message: str
