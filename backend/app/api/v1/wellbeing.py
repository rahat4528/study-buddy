from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_optional_user
from app.core.database import get_db
from app.core.encryption import decrypt_journal_text, encrypt_journal_text
from app.models import (
    ContentTag,
    DuaItem,
    HadithItem,
    Helpline,
    JournalEntry,
    MoodCheckin,
    QuranItem,
    Tag,
    User,
)
from app.schemas.wellbeing import (
    HelplineOut,
    JournalEntryCreate,
    JournalEntryOut,
    MoodCheckinCreate,
    MoodCheckinOut,
    OverwhelmedRequest,
    OverwhelmedResponse,
)
from app.services.content_service import (
    build_direct_islamic_guidance,
    infer_topic_from_message,
    serialize_dua,
    serialize_hadith,
    serialize_quran,
)
from app.services.crisis_detector import (
    build_crisis_payload,
    contains_crisis_signal,
    detect_input_language,
)

router = APIRouter(prefix="/wellbeing", tags=["Wellbeing, Journal & Crisis Safety"])


@router.get("/helplines", response_model=list[HelplineOut])
def list_helplines(
    country_code: str = Query(default="BD", max_length=8),
    db: Session = Depends(get_db),
):
    code = country_code.upper()
    rows = (
        db.query(Helpline)
        .filter(Helpline.is_active.is_(True), Helpline.country_code.in_([code, "INTL"]))
        .all()
    )
    rows_sorted = sorted(rows, key=lambda r: (0 if r.country_code == code else 1, 0 if r.is_emergency else 1))
    return [HelplineOut.model_validate(r) for r in rows_sorted]


@router.get("/mood-checkins", response_model=list[MoodCheckinOut])
def list_mood_checkins(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(MoodCheckin)
        .filter_by(user_id=user.id)
        .order_by(MoodCheckin.created_at.desc())
        .limit(30)
        .all()
    )
    return [MoodCheckinOut.model_validate(r) for r in rows]


@router.post("/mood-checkins", response_model=MoodCheckinOut, status_code=status.HTTP_201_CREATED)
def create_mood_checkin(
    payload: MoodCheckinCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if contains_crisis_signal(payload.note):
        lang = detect_input_language(payload.note)
        return MoodCheckinOut(
            id=None,
            mood_score=payload.mood_score,
            emotion_label=payload.emotion_label,
            stress_level=payload.stress_level,
            note="",
            created_at=None,
            crisis_safety=build_crisis_payload(db, payload.country_code, lang),
        )

    row = MoodCheckin(
        user_id=user.id,
        mood_score=payload.mood_score,
        emotion_label=payload.emotion_label,
        stress_level=payload.stress_level,
        note=payload.note,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return MoodCheckinOut.model_validate(row)


@router.get("/journal", response_model=list[JournalEntryOut])
def list_journal_entries(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(JournalEntry)
        .filter_by(user_id=user.id)
        .order_by(JournalEntry.created_at.desc())
        .all()
    )
    return [
        JournalEntryOut(
            id=r.id,
            prompt_type=r.prompt_type,
            title=decrypt_journal_text(r.encrypted_title) if r.encrypted_title else "",
            content=decrypt_journal_text(r.encrypted_content),
            created_at=r.created_at,
            updated_at=r.updated_at,
        )
        for r in rows
    ]


@router.post("/journal", response_model=JournalEntryOut, status_code=status.HTTP_201_CREATED)
def create_journal_entry(
    payload: JournalEntryCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    combined = f"{payload.title}\n{payload.content}"
    if contains_crisis_signal(combined):
        lang = detect_input_language(combined)
        return JournalEntryOut(
            id=None,
            prompt_type=payload.prompt_type,
            title="",
            content="",
            created_at=None,
            updated_at=None,
            crisis_safety=build_crisis_payload(db, payload.country_code, lang),
        )

    entry = JournalEntry(
        user_id=user.id,
        prompt_type=payload.prompt_type,
        encrypted_title=encrypt_journal_text(payload.title) if payload.title else "",
        encrypted_content=encrypt_journal_text(payload.content),
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return JournalEntryOut(
        id=entry.id,
        prompt_type=entry.prompt_type,
        title=payload.title,
        content=payload.content,
        created_at=entry.created_at,
        updated_at=entry.updated_at,
        crisis_safety=None,
    )


@router.delete("/journal/{entry_id}")
def delete_journal_entry(entry_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.query(JournalEntry).filter_by(id=entry_id, user_id=user.id).first()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    db.delete(row)
    db.commit()
    return {"deleted": True}


@router.post("/overwhelmed", response_model=OverwhelmedResponse)
def overwhelmed_support(
    payload: OverwhelmedRequest,
    _user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    text_input = f"{payload.feeling} {payload.message}".strip()
    lang = detect_input_language(payload.message or payload.feeling)

    if contains_crisis_signal(text_input):
        return OverwhelmedResponse(
            language=lang,
            crisis_safety=build_crisis_payload(db, payload.country_code, lang),
            direct_reply=(
                "আপনি একা নন। এখনই নিচের কোনো একজন বিশ্বস্ত মানুষ বা হেল্পলাইনে কথা বলুন।"
                if lang == "bn"
                else "You are not alone. Please reach out to a trusted person or one of the helplines right now."
            ),
            practical_steps=[],
        )

    topic = infer_topic_from_message(text_input)
    direct_reply, steps = build_direct_islamic_guidance(topic, lang, payload.hours_until_exam)

    def _pick_published_by_tag(model, ctype: str):
        q = (
            db.query(model)
            .join(ContentTag, (ContentTag.content_id == model.id) & (ContentTag.content_type == ctype))
            .join(Tag, Tag.id == ContentTag.tag_id)
            .filter(model.status == "published", Tag.slug == topic)
        )
        return q.first() or db.query(model).filter(model.status == "published").first()

    ayah = _pick_published_by_tag(QuranItem, "quran")
    hadith = _pick_published_by_tag(HadithItem, "hadith")
    dua = _pick_published_by_tag(DuaItem, "dua")

    return OverwhelmedResponse(
        language=lang,
        crisis_safety=None,
        direct_reply=direct_reply,
        practical_steps=steps,
        ayah=serialize_quran(db, ayah) if ayah else None,
        hadith=serialize_hadith(db, hadith) if hadith else None,
        dua=serialize_dua(db, dua) if dua else None,
    )
