from __future__ import annotations

from datetime import date, datetime
from typing import Any
from pydantic import BaseModel, Field


class TagOut(BaseModel):
    id: str
    slug: str
    name_en: str
    name_bn: str
    name_ar: str
    name_ur: str

    model_config = {"from_attributes": True}


class QuranItemOut(BaseModel):
    id: str
    surah_number: int
    ayah_number: int
    surah_name_en: str
    surah_name_ar: str
    reference: str
    arabic_text: str
    translation_en: str
    translation_bn: str
    translation_ur: str
    translator_en: str
    translator_bn: str
    translator_ur: str
    source_name: str
    source_license: str
    source_url: str
    source_checksum: str
    status: str
    verified_by: str | None
    reviewed_at: datetime | None
    mood_tags: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class HadithItemOut(BaseModel):
    id: str
    collection: str
    book_number: int
    book_name: str
    hadith_number: str
    numbering_system: str
    sunnah_reference: str
    reference: str
    narrator: str
    arabic_text: str
    translation_en: str
    translation_bn: str
    translation_ur: str
    translator_en: str
    translator_bn: str
    translator_ur: str
    source_name: str
    source_license: str
    source_url: str
    source_checksum: str
    status: str
    verified_by: str | None
    reviewed_at: datetime | None
    mood_tags: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class DuaItemOut(BaseModel):
    id: str
    category: str
    title_en: str
    title_bn: str
    arabic_text: str
    transliteration: str
    translation_en: str
    translation_bn: str
    translation_ur: str
    translator_en: str
    reference: str
    source_name: str
    source_license: str
    source_checksum: str
    audio_url: str | None
    status: str
    verified_by: str | None
    reviewed_at: datetime | None
    mood_tags: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class ArticleOut(BaseModel):
    id: str
    slug: str
    category: str
    card_type: str = "Wellbeing tip"
    title_en: str
    title_bn: str
    summary_en: str
    body_en: str
    body_bn: str
    read_time_minutes: int
    source_checksum: str
    status: str
    verified_by: str | None
    reviewed_at: datetime | None
    mood_tags: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class DailyContentResponse(BaseModel):
    date: date
    ayah: QuranItemOut | None
    hadith: HadithItemOut | None
    dua: DuaItemOut | None
    scholar_notice: str = "For religious rulings, consult a qualified scholar."


class LibraryResponse(BaseModel):
    tags: list[TagOut]
    quran_items: list[QuranItemOut]
    hadith_items: list[HadithItemOut]
    dua_items: list[DuaItemOut]
    articles: list[ArticleOut]


class FavoriteCreateRequest(BaseModel):
    content_type: str = Field(pattern="^(quran|hadith|dua|article)$")
    content_id: str = Field(min_length=1, max_length=64)


class FavoriteOut(BaseModel):
    id: str
    content_type: str
    content_id: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ContentPackOut(BaseModel):
    id: str
    version: int
    sha256_checksum: str
    hmac_signature: str
    payload: dict[str, Any]
    published_by: str
    created_at: datetime

    model_config = {"from_attributes": True}
