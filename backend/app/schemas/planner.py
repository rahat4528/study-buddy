from __future__ import annotations

from datetime import date, datetime
from pydantic import BaseModel, Field


class SubjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    color_hex: str = Field(default="#2E7D5B", max_length=16)
    difficulty: int = Field(default=3, ge=1, le=5)
    priority: int = Field(default=3, ge=1, le=5)


class SubjectOut(BaseModel):
    id: str
    name: str
    color_hex: str
    difficulty: int
    priority: int
    created_at: datetime

    model_config = {"from_attributes": True}


class TopicCreate(BaseModel):
    subject_id: str
    title: str = Field(min_length=1, max_length=200)
    difficulty: int = Field(default=3, ge=1, le=5)
    priority: int = Field(default=3, ge=1, le=5)
    estimated_minutes: int = Field(default=45, ge=10, le=300)


class TopicUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    difficulty: int | None = Field(default=None, ge=1, le=5)
    priority: int | None = Field(default=None, ge=1, le=5)
    estimated_minutes: int | None = Field(default=None, ge=10, le=300)
    completed: bool | None = None


class TopicOut(BaseModel):
    id: str
    subject_id: str
    title: str
    difficulty: int
    priority: int
    estimated_minutes: int
    completed: bool
    revision_stage: int
    next_revision_date: date | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ExamCreate(BaseModel):
    subject_id: str | None = None
    title: str = Field(min_length=1, max_length=200)
    exam_date: date
    target_grade: str | None = Field(default=None, max_length=32)
    notes: str = Field(default="", max_length=1000)


class ExamOut(BaseModel):
    id: str
    subject_id: str | None
    title: str
    exam_date: date
    target_grade: str | None
    notes: str
    days_remaining: int = 0
    created_at: datetime

    model_config = {"from_attributes": True}


class BlockedWindow(BaseModel):
    """Prayer, Jumuah, or Ramadan suhoor/iftar/taraweeh interval computed offline on device."""

    label: str = Field(max_length=64)
    start_time: str = Field(pattern="^([01]\\d|2[0-3]):[0-5]\\d$")
    end_time: str = Field(pattern="^([01]\\d|2[0-3]):[0-5]\\d$")
    day_of_week: int | None = Field(default=None, ge=0, le=6)


class WeeklyPlanGenerateRequest(BaseModel):
    week_start: date
    daily_study_hours: float = Field(default=3.0, ge=0.5, le=14.0)
    ramadan_mode: bool = False
    blocked_windows: list[BlockedWindow] = Field(default_factory=list)


class PlanItemOut(BaseModel):
    id: str
    subject_id: str | None
    topic_id: str | None
    title: str
    scheduled_date: date
    start_time: str
    duration_minutes: int
    status: str
    is_revision: bool
    ramadan_slot: str | None
    sort_order: int
    created_at: datetime

    model_config = {"from_attributes": True}


class PlanItemUpdate(BaseModel):
    scheduled_date: date | None = None
    start_time: str | None = Field(default=None, pattern="^([01]\\d|2[0-3]):[0-5]\\d$")
    duration_minutes: int | None = Field(default=None, ge=15, le=240)
    status: str | None = Field(default=None, pattern="^(planned|completed|missed|rescheduled|recovered)$")
    sort_order: int | None = Field(default=None, ge=0)


class WeeklySummaryOut(BaseModel):
    week_start: date
    total_planned: int
    completed: int
    missed: int
    planned_minutes: int
    completed_minutes: int
    completion_rate: float
    gentle_message: str
