from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR / "content" / "scripts"))

from import_seed import seed_database  # noqa: E402
from validate_content import validate_hadith_item, validate_quran_item, validate_seed_directory  # noqa: E402

from app.core.database import Base, get_db  # noqa: E402
from app.core.encryption import decrypt_text, encrypt_text  # noqa: E402
from app.core.security import create_access_token, decode_token, hash_password, verify_password  # noqa: E402
from app.main import app  # noqa: E402
from app.models import ContentPack, EncryptedBlob, FeatureFlag, HadithItem, Helpline, QuranItem, Tag  # noqa: E402


@pytest.fixture()
def test_db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    db = TestingSessionLocal()
    try:
        yield db, engine
    finally:
        db.close()


def test_verified_seed_directory_passes_validation():
    errors = validate_seed_directory(ROOT_DIR / "content" / "seed")
    assert errors == [], f"Unexpected validation errors: {errors}"


def test_validator_rejects_quran_missing_reference():
    bad_item = {
        "surah_number": 94,
        "ayah_number": 5,
        "reference": "",
        "arabic_text": "فَإِنَّ مَعَ الْعُسْرِ يُسْرًا",
        "translation_en": "For indeed, with hardship will be ease.",
        "translation_bn": "নিশ্চয় কষ্টের সাথে স্বস্তি রয়েছে।",
        "translation_ur": "بیشک مشکل کے ساتھ آسانی ہے۔",
        "source_name": "Tanzil",
        "source_license": "CC BY 3.0",
        "status": "published",
        "verified_by": "Scholar",
        "tags": ["hope-and-ease"],
    }
    errors = validate_quran_item(bad_item, {"hope-and-ease"}, 0)
    assert any("reference" in e for e in errors)


def test_validator_rejects_non_bukhari_muslim_hadith():
    bad_hadith = {
        "collection": "Unverified Collection",
        "book_number": 1,
        "book_name": "Book 1",
        "hadith_number": "1",
        "numbering_system": "Fath al-Bari",
        "sunnah_reference": "sunnah.com/other:1",
        "narrator": "Narrator",
        "reference": "Unverified 1",
        "arabic_text": "إنما الأعمال بالنيات",
        "translation_en": "Actions are by intentions.",
        "translation_bn": "কাজ নিয়তের উপর নির্ভরশীল।",
        "translation_ur": "اعمال کا دارومدار نیتوں پر ہے۔",
        "translator_en": "Translator",
        "source_name": "Test",
        "source_license": "MIT",
        "source_checksum": "abc",
        "status": "published",
        "verified_by": "Scholar",
        "reviewed_at": "2026-12-06T00:00:00+00:00",
        "tags": ["sincerity"],
    }
    errors = validate_hadith_item(bad_hadith, {"sincerity"}, 0)
    assert any("collection" in e for e in errors)


def test_schema_creates_all_required_tables(test_db):
    _, engine = test_db
    tables = set(inspect(engine).get_table_names())
    required = {
        "users",
        "profiles",
        "subjects",
        "topics",
        "exams",
        "study_sessions",
        "plan_items",
        "mood_checkins",
        "journal_entries",
        "encrypted_blobs",
        "content_packs",
        "quran_items",
        "hadith_items",
        "dua_items",
        "articles",
        "tags",
        "content_tags",
        "favorites",
        "helplines",
        "feature_flags",
        "audit_logs",
        "content_reviews",
    }
    assert required.issubset(tables)


def test_seed_import_idempotent_and_flags_audio_off(test_db):
    db, _ = test_db
    counts_first = seed_database(db_session=db)
    assert counts_first["quran"] == 60
    assert counts_first["hadith"] == 40
    assert counts_first["duas"] == 30
    assert counts_first["articles"] == 30
    assert counts_first["helplines"] >= 8

    # Running twice is idempotent
    counts_second = seed_database(db_session=db)
    assert all(v == 0 for v in counts_second.values())

    # Rule 11: Audio flag MUST be OFF until recitation licenses are confirmed
    audio_flag = db.query(FeatureFlag).filter_by(key="audio_duas_enabled").first()
    assert audio_flag is not None
    assert audio_flag.enabled is False

    # Signed content pack v1 created
    pack = db.query(ContentPack).filter_by(is_active=True).first()
    assert pack is not None and pack.version == 1

    # Bukhari 5678 (treatment) present and only Bukhari/Muslim used
    bukhari_5678 = db.query(HadithItem).filter_by(collection="Sahih al-Bukhari", hadith_number="5678").first()
    assert bukhari_5678 is not None and bukhari_5678.numbering_system == "Fath al-Bari"
    for h in db.query(HadithItem).all():
        assert h.collection in {"Sahih al-Bukhari", "Sahih Muslim"}
        assert h.numbering_system in {"Fath al-Bari", "Muhammad Fu'ad Abd al-Baqi"}
        assert h.sunnah_reference.startswith("sunnah.com/")
    assert db.query(QuranItem).count() == 60
    assert db.query(Tag).count() >= 12
    assert db.query(Helpline).filter_by(country_code="BD").count() >= 2


def test_encryption_and_security_helpers():
    secret = "My private exam anxiety journal entry — আমি চিন্তিত"
    cipher = encrypt_text(secret)
    assert cipher != secret
    assert secret not in cipher
    assert decrypt_text(cipher) == secret

    pwd_hash = hash_password("StrongStudentPass!99")
    assert verify_password("StrongStudentPass!99", pwd_hash) is True
    assert verify_password("WrongPass", pwd_hash) is False

    token = create_access_token("user-123", "student")
    claims = decode_token(token)
    assert claims["sub"] == "user-123"
    assert claims["role"] == "student"


def test_health_endpoint(test_db):
    db, _ = test_db

    def _override_db():
        yield db

    app.dependency_overrides[get_db] = _override_db
    client = TestClient(app)
    resp = client.get("/health")
    app.dependency_overrides.clear()
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
