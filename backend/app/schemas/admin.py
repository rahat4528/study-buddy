from __future__ import annotations

from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field


class AdminQuranCreate(BaseModel):
    surah_number: int = Field(ge=1, le=114)
    ayah_number: int = Field(ge=1)
    surah_name_en: str = Field(min_length=1, max_length=120)
    surah_name_ar: str = Field(min_length=1, max_length=120)
    reference: str = Field(min_length=3, max_length=64)
    arabic_text: str = Field(min_length=1)
    translation_en: str = Field(min_length=1)
    translation_bn: str = Field(min_length=1)
    translation_ur: str = Field(min_length=1)
    translator_en: str = Field(default="Saheeh International", min_length=1, max_length=160)
    translator_bn: str = Field(default="Muhiuddin Khan", min_length=1, max_length=160)
    translator_ur: str = Field(default="Fateh Muhammad Jalandhry", min_length=1, max_length=160)
    source_name: str = Field(min_length=1, max_length=200)
    source_license: str = Field(min_length=1, max_length=200)
    source_url: str = Field(default="", max_length=300)
    tags: list[str] = Field(default_factory=list)


class AdminHadithCreate(BaseModel):
    collection: str = Field(pattern="^(Sahih al-Bukhari|Sahih Muslim)$")
    book_number: int = Field(ge=1)
    book_name: str = Field(min_length=1, max_length=200)
    hadith_number: str = Field(min_length=1, max_length=32)
    numbering_system: str = Field(pattern="^(Fath al-Bari|Muhammad Fu'ad Abd al-Baqi)$")
    sunnah_reference: str = Field(min_length=3, max_length=160)
    reference: str = Field(min_length=3, max_length=160)
    narrator: str = Field(min_length=1, max_length=200)
    arabic_text: str = Field(min_length=1)
    translation_en: str = Field(min_length=1)
    translation_bn: str = Field(min_length=1)
    translation_ur: str = Field(min_length=1)
    translator_en: str = Field(default="", max_length=160)
    translator_bn: str = Field(default="", max_length=160)
    translator_ur: str = Field(default="", max_length=160)
    source_name: str = Field(min_length=1, max_length=200)
    source_license: str = Field(min_length=1, max_length=200)
    source_url: str = Field(default="", max_length=300)
    tags: list[str] = Field(default_factory=list)


class AdminDuaCreate(BaseModel):
    category: str = Field(
        pattern="^(before_beginning_work|for_increase_in_knowledge|for_ease_in_difficulty|for_anxiety_and_worry|for_reliance_on_allah)$"
    )
    title_en: str = Field(min_length=1, max_length=200)
    title_bn: str = Field(min_length=1, max_length=200)
    arabic_text: str = Field(min_length=1)
    transliteration: str = Field(min_length=1)
    translation_en: str = Field(min_length=1)
    translation_bn: str = Field(min_length=1)
    translation_ur: str = Field(min_length=1)
    translator_en: str = Field(default="", max_length=160)
    reference: str = Field(min_length=3, max_length=160)
    source_name: str = Field(min_length=1, max_length=200)
    source_license: str = Field(min_length=1, max_length=200)
    audio_url: str | None = Field(default=None, max_length=300)
    tags: list[str] = Field(default_factory=list)


class AdminArticleCreate(BaseModel):
    slug: str = Field(min_length=2, max_length=160)
    category: str = Field(min_length=2, max_length=64)
    card_type: str = Field(default="Wellbeing tip", pattern="^(Study tip|Wellbeing tip)$")
    title_en: str = Field(min_length=1, max_length=200)
    title_bn: str = Field(min_length=1, max_length=200)
    summary_en: str = Field(min_length=1)
    body_en: str = Field(min_length=1)
    body_bn: str = Field(min_length=1)
    read_time_minutes: int = Field(default=3, ge=1, le=30)
    mood_tags: list[str] = Field(default_factory=lambda: ["overwhelmed"])
    tags: list[str] = Field(default_factory=list)


class ReviewTransitionRequest(BaseModel):
    to_status: str = Field(pattern="^(draft|reviewed|published)$")
    verified_by: str = Field(default="", max_length=200)
    notes: str = Field(default="", max_length=1000)


class HelplineCreate(BaseModel):
    country_code: str = Field(min_length=2, max_length=8)
    country_name: str = Field(min_length=2, max_length=120)
    name: str = Field(min_length=2, max_length=200)
    phone: str = Field(min_length=2, max_length=80)
    sms_or_chat: str | None = Field(default=None, max_length=200)
    hours: str = Field(default="24/7", max_length=120)
    notes: str = Field(default="", max_length=1000)
    is_emergency: bool = False
    is_active: bool = True


class FeatureFlagOut(BaseModel):
    id: str
    key: str
    enabled: bool
    description: str
    updated_at: datetime

    model_config = {"from_attributes": True}


class FeatureFlagUpdate(BaseModel):
    enabled: bool
    description: str | None = None


class AuditLogOut(BaseModel):
    id: str
    actor_email: str
    action: str
    target_type: str
    target_id: str
    details: dict[str, Any]
    created_at: datetime

    model_config = {"from_attributes": True}


class AggregateAnalyticsOut(BaseModel):
    total_users: int
    total_study_sessions: int
    total_study_minutes: int
    published_quran: int
    published_hadith: int
    published_duas: int
    published_articles: int
    pending_review_count: int
    popular_topics: list[dict[str, Any]]
    privacy_note: str = "Aggregate counts only. Individual journals and mood entries are never exposed to admins."
