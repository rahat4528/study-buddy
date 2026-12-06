from __future__ import annotations

from datetime import date, datetime
from pydantic import BaseModel, Field


class StudySessionCreate(BaseModel):
    subject_id: str | None = None
    duration_minutes: int = Field(ge=1, le=300)
    pomodoro_cycles: int = Field(default=1, ge=1, le=16)
    paused_for_prayer: bool = False
    ambient_mode: str = Field(default="silence", max_length=32)


class StudySessionOut(BaseModel):
    id: str
    subject_id: str | None
    duration_minutes: int
    pomodoro_cycles: int
    paused_for_prayer: bool
    ambient_mode: str
    completed_at: datetime

    model_config = {"from_attributes": True}


class FocusStatsOut(BaseModel):
    total_sessions: int
    total_minutes: int
    today_minutes: int
    current_streak_days: int
    longest_streak_days: int
    gentle_encouragement: str
    badges: list[str]


class WeeklyReflectionCreate(BaseModel):
    week_start: date
    wins: str = Field(default="", max_length=2000)
    challenges: str = Field(default="", max_length=2000)
    gratitude_note: str = Field(default="", max_length=2000)
    next_week_niyyah: str = Field(default="", max_length=1000)


class WeeklyReflectionOut(BaseModel):
    id: str
    week_start: date
    wins: str
    challenges: str
    gratitude_note: str
    next_week_niyyah: str
    created_at: datetime

    model_config = {"from_attributes": True}


class DailyMotivationOut(BaseModel):
    date: date
    niyyah_statement: str
    why_i_study: str
    motivation_title: str
    motivation_message: str
    arabic_reminder: str
    reference: str
