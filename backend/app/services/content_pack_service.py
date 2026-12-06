from __future__ import annotations

import hashlib
import hmac
import json
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import Article, ContentPack, DuaItem, HadithItem, Helpline, QuranItem, Tag
from app.services.content_service import serialize_article, serialize_dua, serialize_hadith, serialize_quran


def publish_signed_content_pack(db: Session, published_by: str) -> ContentPack:
    """Compiles all published items + active helplines into a signed, checksum-verified ContentPack."""
    quran = [serialize_quran(db, x).model_dump(mode="json") for x in db.query(QuranItem).filter_by(status="published").all()]
    hadith = [serialize_hadith(db, x).model_dump(mode="json") for x in db.query(HadithItem).filter_by(status="published").all()]
    duas = [serialize_dua(db, x).model_dump(mode="json") for x in db.query(DuaItem).filter_by(status="published").all()]
    articles = [serialize_article(db, x).model_dump(mode="json") for x in db.query(Article).filter_by(status="published").all()]
    tags = [
        {"slug": t.slug, "name_en": t.name_en, "name_bn": t.name_bn, "name_ar": t.name_ar, "name_ur": t.name_ur}
        for t in db.query(Tag).all()
    ]
    helplines = [
        {
            "country_code": h.country_code,
            "country_name": h.country_name,
            "name": h.name,
            "phone": h.phone,
            "sms_or_chat": h.sms_or_chat,
            "hours": h.hours,
            "notes": h.notes,
            "is_emergency": h.is_emergency,
        }
        for h in db.query(Helpline).filter_by(is_active=True).all()
    ]

    payload = {
        "tags": tags,
        "quran_items": quran,
        "hadith_items": hadith,
        "dua_items": duas,
        "articles": articles,
        "helplines": helplines,
    }
    canonical_bytes = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    sha256_checksum = hashlib.sha256(canonical_bytes).hexdigest()
    signing_key = get_settings().jwt_secret_key.encode("utf-8")
    hmac_signature = hmac.new(signing_key, canonical_bytes, hashlib.sha256).hexdigest()

    latest = db.query(ContentPack).order_by(ContentPack.version.desc()).first()
    next_version = (latest.version + 1) if latest else 1
    db.query(ContentPack).filter(ContentPack.is_active.is_(True)).update({"is_active": False})

    pack = ContentPack(
        version=next_version,
        sha256_checksum=sha256_checksum,
        hmac_signature=hmac_signature,
        payload=payload,
        published_by=published_by,
        is_active=True,
    )
    db.add(pack)
    db.commit()
    db.refresh(pack)
    return pack
