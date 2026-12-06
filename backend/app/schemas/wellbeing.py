from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, Field

from app.schemas.content import DuaItemOut, HadithItemOut, QuranItemOut


class HelplineOut(BaseModel):
    id: str
    country_code: str
    country_name: str
    name: str
    phone: str
    sms_or_chat: str | None
    hours: str
    notes: str
    is_emergency: bool
    is_active: bool

    model_config = {"from_attributes": True}


class CrisisSafetyPayload(BaseModel):
    crisis_detected: bool
    language: str
    gentle_message: str
    trusted_person_prompt: str
    disclaimer: str = "Study Buddy provides wellbeing support, not medical diagnosis or therapy."
    helplines: list[HelplineOut]


class MoodCheckinCreate(BaseModel):
    mood_score: int = Field(ge=1, le=5)
    emotion_label: str = Field(default="anxious", pattern="^(calm|hopeful|tired|anxious|overwhelmed)$")
    stress_level: int = Field(default=3, ge=1, le=5)
    note: str = Field(default="", max_length=500)
    country_code: str = Field(default="BD", min_length=2, max_length=8)


class MoodCheckinOut(BaseModel):
    id: str | None = None
    mood_score: int
    emotion_label: str
    stress_level: int
    note: str
    created_at: datetime | None = None
    crisis_safety: CrisisSafetyPayload | None = None

    model_config = {"from_attributes": True}


class JournalEntryCreate(BaseModel):
    prompt_type: str = Field(default="free", pattern="^(gratitude|worry_dump|what_i_can_control|free|freeform)$")
    title: str = Field(default="", max_length=200)
    content: str = Field(min_length=1, max_length=8000)
    country_code: str = Field(default="BD", min_length=2, max_length=8)


class JournalEntryOut(BaseModel):
    id: str | None = None
    prompt_type: str
    title: str
    content: str
    created_at: datetime | None = None
    updated_at: datetime | None = None
    crisis_safety: CrisisSafetyPayload | None = None


class OverwhelmedRequest(BaseModel):
    feeling: str = Field(default="anxious", max_length=200)
    hours_until_exam: int = Field(default=24, ge=0, le=2000)
    message: str = Field(default="", max_length=2000)
    country_code: str = Field(default="BD", min_length=2, max_length=8)


class OverwhelmedResponse(BaseModel):
    language: str
    crisis_safety: CrisisSafetyPayload | None = None
    direct_reply: str
    practical_steps: list[str]
    ayah: QuranItemOut | None = None
    hadith: HadithItemOut | None = None
    dua: DuaItemOut | None = None
    scholar_notice: str = "For religious rulings, consult a qualified scholar."


class AssistantRetrieveRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    country_code: str = Field(default="BD", min_length=2, max_length=8)


class AssistantRetrieveResponse(BaseModel):
    language: str
    crisis_safety: CrisisSafetyPayload | None = None
    reply: str
    quran_items: list[QuranItemOut] = Field(default_factory=list)
    hadith_items: list[HadithItemOut] = Field(default_factory=list)
    dua_items: list[DuaItemOut] = Field(default_factory=list)
    scholar_notice: str = "For religious rulings, consult a qualified scholar."
