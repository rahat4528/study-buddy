from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_optional_user
from app.core.database import get_db
from app.models import DuaItem, FeatureFlag, HadithItem, QuranItem, User
from app.schemas.wellbeing import AssistantRetrieveRequest, AssistantRetrieveResponse
from app.services.content_service import (
    build_direct_islamic_guidance,
    infer_topic_from_message,
    is_fatwa_or_ruling_query,
    search_published_library,
    serialize_dua,
    serialize_hadith,
    serialize_quran,
)
from app.services.crisis_detector import (
    build_crisis_payload,
    contains_crisis_signal,
    detect_input_language,
)

router = APIRouter(prefix="/assistant", tags=["Optional Retrieval Assistant"])


@router.post("/retrieve", response_model=AssistantRetrieveResponse)
def retrieve_islamic_guidance(
    payload: AssistantRetrieveRequest,
    _user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    flag = db.query(FeatureFlag).filter_by(key="ai_assistant_enabled").first()
    if not flag or not flag.enabled:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Optional retrieval assistant is disabled by feature flag.",
        )

    lang = detect_input_language(payload.message)

    # Rule 5: Crisis safety check always executes first
    if contains_crisis_signal(payload.message):
        return AssistantRetrieveResponse(
            language=lang,
            crisis_safety=build_crisis_payload(db, payload.country_code, lang),
            reply=(
                "আপনার জীবন মূল্যবান। এখনই একজন বিশ্বস্ত মানুষ বা হেল্পলাইনে কথা বলুন।"
                if lang == "bn"
                else "Your life matters. Please talk to a trusted person or helpline right now."
            ),
        )

    # Rule 4: Never issue fatwas or religious rulings
    if is_fatwa_or_ruling_query(payload.message):
        return AssistantRetrieveResponse(
            language=lang,
            reply=(
                "আমি কোনো ফতোয়া বা শরয়ি বিধান দিতে পারি না। ধর্মীয় বিধানের জন্য অনুগ্রহ করে একজন যোগ্য আলেমের পরামর্শ নিন।"
                if lang == "bn"
                else "I cannot give fatwas or religious rulings. For religious rulings, please consult a qualified scholar."
            ),
        )

    # Retrieval-only from published DB rows; short, direct, easy words, matching student language
    topic = infer_topic_from_message(payload.message)
    reply, _ = build_direct_islamic_guidance(topic, lang)
    q_items, h_items, d_items, _ = search_published_library(db, tag_slug=topic)

    if not q_items:
        first_q = db.query(QuranItem).filter(QuranItem.status == "published").first()
        if first_q:
            q_items = [serialize_quran(db, first_q)]
    if not h_items:
        first_h = db.query(HadithItem).filter(HadithItem.status == "published").first()
        if first_h:
            h_items = [serialize_hadith(db, first_h)]
    if not d_items:
        first_d = db.query(DuaItem).filter(DuaItem.status == "published").first()
        if first_d:
            d_items = [serialize_dua(db, first_d)]

    return AssistantRetrieveResponse(
        language=lang,
        reply=reply,
        quran_items=q_items[:2],
        hadith_items=h_items[:2],
        dua_items=d_items[:2],
    )
