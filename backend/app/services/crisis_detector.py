from __future__ import annotations

import re
from sqlalchemy.orm import Session

from app.models import Helpline
from app.schemas.wellbeing import CrisisSafetyPayload, HelplineOut

_ENGLISH_CRISIS_PATTERNS = [
    r"\bkill\s+myself\b",
    r"\bend\s+my\s+life\b",
    r"\bwant\s+to\s+die\b",
    r"\bdon'?t\s+want\s+to\s+live\b",
    r"\bno\s+point\s+in\s+living\b",
    r"\bno\s+reason\s+to\s+live\b",
    r"\bsuicid(e|al)\b",
    r"\bself[- ]?harm\b",
    r"\bhurt\s+myself\b",
    r"\bcut\s+myself\b",
    r"\bbetter\s+off\s+dead\b",
    r"\bhopeless\s+and\s+done\b",
]

_BENGALI_CRISIS_PHRASES = [
    "আত্মহত্যা",
    "মরে যেতে চাই",
    "মরতে চাই",
    "বেঁচে থেকে লাভ নেই",
    "বাঁচার ইচ্ছা নেই",
    "নিজেকে শেষ",
    "নিজেকে আঘাত",
    "জীবন শেষ",
    "আর বেঁচে থাকতে চাই না",
    "আত্মঘাতী",
    # Common Banglish phrases
    "more jete chai",
    "morte chai",
    "beche theke lav nei",
    "nijeke shesh",
    "atmahatya",
    "bachar iccha nei",
    "hurt myself",
]

_COMPILED_EN = [re.compile(pat, re.IGNORECASE) for pat in _ENGLISH_CRISIS_PATTERNS]


def detect_input_language(text: str) -> str:
    """Detect whether text is Bengali (Unicode or Banglish) or English/Arabic/Urdu."""
    if not text:
        return "en"
    if re.search(r"[\u0980-\u09FF]", text):
        return "bn"
    if re.search(r"[\u0600-\u06FF]", text):
        return "ar"
    lowered = text.lower()
    banglish_hints = ("amar", "ami ", "porashona", "porikkha", "mon kharap", "kosto", "more jete", "nijeke", "allah", "dua ", "ki korbo")
    if any(h in lowered for h in banglish_hints):
        return "bn"
    return "en"


def contains_crisis_signal(text: str) -> bool:
    """Deterministic bilingual (English + Bengali) crisis signal detection."""
    if not text or not text.strip():
        return False
    lowered = text.lower()
    for regex in _COMPILED_EN:
        if regex.search(lowered):
            return True
    for phrase in _BENGALI_CRISIS_PHRASES:
        if phrase in text or phrase in lowered:
            return True
    return False


def build_crisis_payload(db: Session, country_code: str = "BD", language: str = "en") -> CrisisSafetyPayload:
    code = (country_code or "BD").upper()
    rows = (
        db.query(Helpline)
        .filter(Helpline.is_active.is_(True), Helpline.country_code.in_([code, "INTL"]))
        .order_by(Helpline.country_code == code, Helpline.is_emergency.desc())
        .all()
    )
    # Sort so exact country match comes before INTL
    rows_sorted = sorted(rows, key=lambda r: (0 if r.country_code == code else 1, 0 if r.is_emergency else 1))
    if not rows_sorted:
        rows_sorted = db.query(Helpline).filter(Helpline.is_active.is_(True)).limit(5).all()

    if language == "bn":
        gentle_msg = (
            "আপনি এখন খুব কঠিন সময়ের মধ্য দিয়ে যাচ্ছেন, এবং আপনার জীবন অত্যন্ত মূল্যবান। "
            "দয়া করে এই মুহূর্তে একা থাকবেন না — একজন বিশ্বস্ত মানুষ বা নিচের হেল্পলাইনে কথা বলুন।"
        )
        trusted_prompt = "এখনই আপনার মা-বাবা, ঘনিষ্ঠ বন্ধু, শিক্ষক বা কাউন্সেলরের সাথে কথা বলুন।"
    else:
        gentle_msg = (
            "You are carrying a lot right now, and your life matters. "
            "Please do not stay alone with this — reach out to someone you trust or a helpline below right now."
        )
        trusted_prompt = "Talk to a parent, close friend, teacher, or campus counselor right now."

    return CrisisSafetyPayload(
        crisis_detected=True,
        language=language,
        gentle_message=gentle_msg,
        trusted_person_prompt=trusted_prompt,
        helplines=[HelplineOut.model_validate(r) for r in rows_sorted],
    )
