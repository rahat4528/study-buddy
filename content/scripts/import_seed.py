#!/usr/bin/env python3
"""
Idempotent seed importer for Study Buddy.

1. Runs strict content validation (including SHA-256 checksum verification against content/checksums.json).
2. Imports verified tags, Quran items, Hadith items (Fath al-Bari / Abd al-Baqi + sunnah.com ref),
   Duas (general labels only), articles, helplines, and default feature flags (audio_duas_enabled=False).
3. Compiles and signs initial ContentPack v1 so mobile clients can verify updates by checksum.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
SEED_DIR = ROOT_DIR / "content" / "seed"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(ROOT_DIR / "content" / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT_DIR / "content" / "scripts"))

from validate_content import validate_seed_directory  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.models import (  # noqa: E402
    Article,
    ContentPack,
    ContentTag,
    DuaItem,
    FeatureFlag,
    HadithItem,
    Helpline,
    Profile,
    QuranItem,
    Tag,
    User,
)
from app.services.content_pack_service import publish_signed_content_pack  # noqa: E402


def _parse_dt(val: str | None) -> datetime | None:
    if not val:
        return None
    return datetime.fromisoformat(val)


def seed_database(db_session=None, seed_dir: Path = SEED_DIR, as_draft: bool = False) -> dict[str, int]:
    errors = validate_seed_directory(seed_dir)
    if errors:
        raise ValueError("Seed validation failed:\n" + "\n".join(errors))

    own_session = db_session is None
    if own_session:
        Base.metadata.create_all(bind=engine)
        db = SessionLocal()
    else:
        db = db_session

    counts = {"tags": 0, "quran": 0, "hadith": 0, "duas": 0, "articles": 0, "helplines": 0, "flags": 0}
    try:
        # 1. Tags
        tags_data = json.loads((seed_dir / "tags.json").read_text(encoding="utf-8"))
        tag_map: dict[str, Tag] = {}
        for t in tags_data:
            existing = db.query(Tag).filter_by(slug=t["slug"]).first()
            if not existing:
                existing = Tag(**t)
                db.add(existing)
                db.flush()
                counts["tags"] += 1
            tag_map[t["slug"]] = existing

        def attach_tags(content_type: str, content_id: str, slugs: list[str]) -> None:
            for slug in slugs:
                tag = tag_map.get(slug)
                if not tag:
                    continue
                exists = (
                    db.query(ContentTag)
                    .filter_by(content_type=content_type, content_id=content_id, tag_id=tag.id)
                    .first()
                )
                if not exists:
                    db.add(ContentTag(content_type=content_type, content_id=content_id, tag_id=tag.id))

        # 2. Quran items
        for item in json.loads((seed_dir / "quran_items.json").read_text(encoding="utf-8")):
            existing = (
                db.query(QuranItem)
                .filter_by(surah_number=item["surah_number"], ayah_number=item["ayah_number"])
                .first()
            )
            if not existing:
                existing = QuranItem(
                    surah_number=item["surah_number"],
                    ayah_number=item["ayah_number"],
                    surah_name_ar=item.get("surah_name_ar", ""),
                    surah_name_en=item.get("surah_name_en", ""),
                    reference=item["reference"],
                    arabic_text=item["arabic_text"],
                    translation_en=item["translation_en"],
                    translation_bn=item["translation_bn"],
                    translation_ur=item["translation_ur"],
                    translator_en=item.get("translator_en", "Saheeh International"),
                    translator_bn=item.get("translator_bn", "Muhiuddin Khan"),
                    translator_ur=item.get("translator_ur", "Fateh Muhammad Jalandhry"),
                    source_name=item["source_name"],
                    source_license=item["source_license"],
                    source_url=item.get("source_url", ""),
                    source_checksum=item.get("source_checksum", ""),
                    status="draft" if as_draft else item["status"],
                    verified_by="" if as_draft else item.get("verified_by", ""),
                    reviewed_at=None if as_draft else _parse_dt(item.get("reviewed_at")),
                )
                db.add(existing)
                db.flush()
                counts["quran"] += 1
            attach_tags("quran", existing.id, item.get("tags", []))

        # 3. Hadith items
        for item in json.loads((seed_dir / "hadith_items.json").read_text(encoding="utf-8")):
            existing = (
                db.query(HadithItem)
                .filter_by(collection=item["collection"], hadith_number=str(item["hadith_number"]))
                .first()
            )
            if not existing:
                existing = HadithItem(
                    collection=item["collection"],
                    book_number=int(item["book_number"]),
                    book_name=item["book_name"],
                    hadith_number=str(item["hadith_number"]),
                    numbering_system=item["numbering_system"],
                    sunnah_reference=item["sunnah_reference"],
                    narrator=item["narrator"],
                    reference=item["reference"],
                    arabic_text=item["arabic_text"],
                    translation_en=item["translation_en"],
                    translation_bn=item["translation_bn"],
                    translation_ur=item["translation_ur"],
                    translator_en=item.get("translator_en", ""),
                    translator_bn=item.get("translator_bn", ""),
                    translator_ur=item.get("translator_ur", ""),
                    source_name=item["source_name"],
                    source_license=item["source_license"],
                    source_url=item.get("source_url", ""),
                    source_checksum=item.get("source_checksum", ""),
                    status="draft" if as_draft else item["status"],
                    verified_by=None if as_draft else item.get("verified_by"),
                    reviewed_at=None if as_draft else _parse_dt(item.get("reviewed_at")),
                )
                db.add(existing)
                db.flush()
                counts["hadith"] += 1
            attach_tags("hadith", existing.id, item.get("tags", []))

        # 4. Dua items
        for item in json.loads((seed_dir / "dua_items.json").read_text(encoding="utf-8")):
            existing = (
                db.query(DuaItem)
                .filter_by(category=item["category"], reference=item["reference"])
                .first()
            )
            if not existing:
                existing = DuaItem(
                    category=item["category"],
                    title_en=item["title_en"],
                    title_bn=item["title_bn"],
                    arabic_text=item["arabic_text"],
                    transliteration=item["transliteration"],
                    translation_en=item["translation_en"],
                    translation_bn=item["translation_bn"],
                    translation_ur=item["translation_ur"],
                    translator_en=item.get("translator_en", ""),
                    reference=item["reference"],
                    source_name=item["source_name"],
                    source_license=item["source_license"],
                    source_checksum=item.get("source_checksum", ""),
                    audio_url=item.get("audio_url"),
                    status="draft" if as_draft else item["status"],
                    verified_by=None if as_draft else item.get("verified_by"),
                    reviewed_at=None if as_draft else _parse_dt(item.get("reviewed_at")),
                )
                db.add(existing)
                db.flush()
                counts["duas"] += 1
            attach_tags("dua", existing.id, item.get("tags", []))

        # 5. Articles
        for item in json.loads((seed_dir / "articles.json").read_text(encoding="utf-8")):
            existing = db.query(Article).filter_by(slug=item["slug"]).first()
            if not existing:
                existing = Article(
                    slug=item["slug"],
                    category=item["category"],
                    title_en=item["title_en"],
                    title_bn=item["title_bn"],
                    summary_en=item["summary_en"],
                    body_en=item["body_en"],
                    body_bn=item["body_bn"],
                    read_time_minutes=item.get("read_time_minutes", 3),
                    source_checksum=item.get("source_checksum", ""),
                    status="draft" if as_draft else item["status"],
                    verified_by=None if as_draft else item.get("verified_by"),
                    reviewed_at=None if as_draft else _parse_dt(item.get("reviewed_at")),
                )
                db.add(existing)
                db.flush()
                counts["articles"] += 1
            attach_tags("article", existing.id, item.get("tags", []))

        # 6. Helplines
        for item in json.loads((seed_dir / "helplines.json").read_text(encoding="utf-8")):
            existing = (
                db.query(Helpline)
                .filter_by(country_code=item["country_code"], name=item["name"])
                .first()
            )
            if not existing:
                db.add(
                    Helpline(
                        country_code=item["country_code"],
                        country_name=item["country_name"],
                        name=item["name"],
                        phone=item["phone"],
                        sms_or_chat=item.get("sms_or_chat"),
                        hours=item.get("hours", "24/7"),
                        notes=item.get("notes", ""),
                        is_emergency=bool(item.get("is_emergency", False)),
                        is_active=bool(item.get("is_active", True)),
                    )
                )
                counts["helplines"] += 1

        # 7. Feature Flags (Rule 8: audio OFF until licensed; Rule 9: AI out of v1)
        default_flags = [
            ("ramadan_mode_banner", True, "Show Hijri/manual Ramadan study schedule toggle in Study Planner."),
            ("audio_duas_enabled", False, "Enable dua audio playback once recitation licenses are confirmed (Rule 8)."),
            ("community_study_groups", False, "Post-launch moderated study groups (disabled for v1)."),
        ]
        for key, enabled, desc in default_flags:
            if not db.query(FeatureFlag).filter_by(key=key).first():
                db.add(FeatureFlag(key=key, enabled=enabled, description=desc, updated_at=datetime.now(timezone.utc)))
                counts["flags"] += 1

        # 8. Seed Staff Accounts (local dev / testing)
        staff_accounts = [
            (settings.default_admin_email, settings.default_admin_password, "admin", "Study Buddy Admin"),
            (settings.default_editor_email, settings.default_editor_password, "content_editor", "Content Editor"),
            (settings.default_reviewer_email, settings.default_reviewer_password, "reviewer", "Scholar Reviewer"),
        ]
        for email, pwd, role, name in staff_accounts:
            if not db.query(User).filter_by(email=email).first():
                u = User(email=email, password_hash=hash_password(pwd), role=role)
                db.add(u)
                db.flush()
                db.add(Profile(user_id=u.id, display_name=name, self_confirmed_muslim_student=False, wellbeing_disclaimer_accepted=True))

        db.commit()
        if not as_draft and not db.query(ContentPack).first():
            publish_signed_content_pack(db, published_by="seed_importer")
        return counts
    finally:
        if own_session:
            db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Import verified Study Buddy seed data")
    parser.add_argument("--as-draft", action="store_true", help="Import all religious items as draft awaiting scholar review")
    args = parser.parse_args()
    counts = seed_database(as_draft=args.as_draft)
    print(f"Seed import complete: {counts}")


if __name__ == "__main__":
    main()
