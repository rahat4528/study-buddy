from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR / "content" / "scripts"))

from import_seed import seed_database  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.core.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import EncryptedBlob, JournalEntry, MoodCheckin, QuranItem  # noqa: E402


@pytest.fixture()
def client_and_db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    db = TestingSessionLocal()
    seed_database(db_session=db)

    def _override_db():
        yield db

    app.dependency_overrides[get_db] = _override_db
    with TestClient(app) as client:
        yield client, db
    app.dependency_overrides.clear()
    db.close()


def _register_student(client: TestClient, email: str = "student1@uni.edu", password: str = "UniStudent!2026"):
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "display_name": "Amina",
            "language": "en",
            "education_level": "university",
            "country_code": "BD",
            "wellbeing_disclaimer_accepted": True,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _login_staff(client: TestClient, email: str, password: str) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_auth_refresh_logout_and_profile(client_and_db):
    client, _ = client_and_db
    reg = _register_student(client)
    headers = {"Authorization": f"Bearer {reg['access_token']}"}

    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["role"] == "student"

    # Refresh rotates token
    ref = client.post("/api/v1/auth/refresh", json={"refresh_token": reg["refresh_token"]})
    assert ref.status_code == 200
    new_refresh = ref.json()["refresh_token"]
    assert new_refresh != reg["refresh_token"]

    # Reusing old refresh token fails
    reuse = client.post("/api/v1/auth/refresh", json={"refresh_token": reg["refresh_token"]})
    assert reuse.status_code == 401

    # Profile update
    upd = client.patch(
        "/api/v1/profile",
        headers=headers,
        json={"niyyah_statement": "Seeking knowledge for Allah's sake", "ramadan_mode": True},
    )
    assert upd.status_code == 200
    assert upd.json()["ramadan_mode"] is True

    # Logout revokes refresh
    out = client.post("/api/v1/auth/logout", headers=headers, json={"refresh_token": new_refresh})
    assert out.status_code == 200
    after = client.post("/api/v1/auth/refresh", json={"refresh_token": new_refresh})
    assert after.status_code == 401


def test_content_library_daily_rotation_and_draft_isolation(client_and_db):
    client, db = client_and_db
    reg = _register_student(client)
    headers = {"Authorization": f"Bearer {reg['access_token']}"}

    # Add a draft Quran ayah (must NEVER appear in student endpoints)
    draft_ayah = QuranItem(
        surah_number=114,
        ayah_number=1,
        surah_name_en="An-Naas",
        surah_name_ar="الناس",
        reference="Quran 114:1",
        arabic_text="قُلْ أَعُوذُ بِرَبِّ النَّاسِ",
        translation_en="Say, I seek refuge in the Lord of mankind",
        translation_bn="বলুন, আমি মানুষের পালনকর্তার আশ্রয় চাই",
        translation_ur="کہہ دو کہ میں لوگوں کے پروردگار کی پناہ مانگتا ہوں",
        source_name="Tanzil",
        source_license="CC BY 3.0",
        status="draft",
    )
    db.add(draft_ayah)
    db.commit()

    lib = client.get("/api/v1/content/library?q=114:1")
    assert lib.status_code == 200
    assert len(lib.json()["quran_items"]) == 0

    # Tag & mood filter & search
    tagged = client.get("/api/v1/content/library?tag=patience&mood=overwhelmed")
    assert tagged.status_code == 200
    assert len(tagged.json()["quran_items"]) >= 1

    # Daily content & favorite
    daily = client.get("/api/v1/content/daily", headers=headers)
    assert daily.status_code == 200
    ayah_id = daily.json()["ayah"]["id"]

    fav = client.post("/api/v1/content/favorites", headers=headers, json={"content_type": "quran", "content_id": ayah_id})
    assert fav.status_code == 201
    favs = client.get("/api/v1/content/favorites", headers=headers)
    assert len(favs.json()) == 1

    # Duas & Articles (Rule 3: accurate general Dua labels)
    duas = client.get("/api/v1/content/duas?category=for_increase_in_knowledge")
    assert duas.status_code == 200 and len(duas.json()) >= 1
    arts = client.get("/api/v1/content/articles")
    assert arts.status_code == 200 and len(arts.json()) == 30

    # Signed, versioned content pack checksum + HMAC verification
    pack_resp = client.get("/api/v1/content/pack/latest")
    assert pack_resp.status_code == 200
    pack = pack_resp.json()
    canonical = json.dumps(pack["payload"], sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    assert hashlib.sha256(canonical).hexdigest() == pack["sha256_checksum"]
    expected_sig = hmac.new(get_settings().jwt_secret_key.encode("utf-8"), canonical, hashlib.sha256).hexdigest()
    assert hmac.compare_digest(expected_sig, pack["hmac_signature"])


def _compute_end_time(start_time: str, duration_minutes: int) -> str:
    hh, mm = map(int, start_time.split(":"))
    total = hh * 60 + mm + duration_minutes
    return f"{total // 60:02d}:{total % 60:02d}"


def test_study_planner_prayer_ramadan_recovery_and_focus(client_and_db):
    client, _ = client_and_db
    reg = _register_student(client)
    headers = {"Authorization": f"Bearer {reg['access_token']}"}

    subj = client.post("/api/v1/planner/subjects", headers=headers, json={"name": "Data Structures", "difficulty": 4, "priority": 5})
    assert subj.status_code == 201
    subj_id = subj.json()["id"]

    topic = client.post("/api/v1/planner/topics", headers=headers, json={"subject_id": subj_id, "title": "Graph Algorithms", "difficulty": 5, "priority": 5})
    assert topic.status_code == 201
    topic_id = topic.json()["id"]

    exam = client.post("/api/v1/planner/exams", headers=headers, json={"subject_id": subj_id, "title": "Final Exam", "exam_date": (date.today() + timedelta(days=10)).isoformat()})
    assert exam.status_code == 201
    assert exam.json()["days_remaining"] == 10

    week_start = date.today().isoformat()
    plan_resp = client.post(
        "/api/v1/planner/plan/generate",
        headers=headers,
        json={
            "week_start": week_start,
            "daily_study_hours": 3.0,
            "ramadan_mode": True,
            "blocked_windows": [
                {"label": "Fajr", "start_time": "04:45", "end_time": "05:30"},
                {"label": "Dhuhr", "start_time": "12:15", "end_time": "12:45"},
                {"label": "Taraweeh", "start_time": "20:00", "end_time": "21:30"},
            ],
        },
    )
    assert plan_resp.status_code == 200
    items = plan_resp.json()
    assert len(items) >= 7
    # Ensure no item overlaps Taraweeh 20:00-21:30
    for it in items:
        end_t = _compute_end_time(it["start_time"], it["duration_minutes"])
        assert not (it["start_time"] < "21:30" and "20:00" < end_t)

    # Mark one missed and recover
    first_id = items[0]["id"]
    client.patch(f"/api/v1/planner/plan/{first_id}", headers=headers, json={"status": "missed"})
    rec = client.post(f"/api/v1/planner/plan/recover-missed?from_date={week_start}", headers=headers)
    assert rec.status_code == 200 and len(rec.json()) == 1

    # Spaced revision
    rev = client.post(f"/api/v1/planner/topics/{topic_id}/spaced-revision", headers=headers)
    assert rev.status_code == 200
    assert rev.json()["revision_stage"] == 1
    assert rev.json()["next_revision_date"] is not None

    # Weekly summary
    summary = client.get(f"/api/v1/planner/summary?week_start={week_start}", headers=headers)
    assert summary.status_code == 200

    # Focus Pomodoro + weekly reflection + stats
    sess = client.post("/api/v1/focus/sessions", headers=headers, json={"subject_id": subj_id, "duration_minutes": 25, "pomodoro_cycles": 1})
    assert sess.status_code == 201
    refl = client.post("/api/v1/focus/reflections", headers=headers, json={"week_start": week_start, "wins": "Finished graphs", "gratitude_note": "Alhamdulillah"})
    assert refl.status_code == 201
    stats = client.get("/api/v1/focus/stats", headers=headers)
    assert stats.status_code == 200
    assert stats.json()["total_minutes"] == 25
    assert "first_step" in stats.json()["badges"]
    assert "weekly_reflector" in stats.json()["badges"]

    mot = client.get("/api/v1/focus/motivation", headers=headers)
    assert mot.status_code == 200
    assert mot.json()["reference"]


def test_encrypted_journal_and_bilingual_crisis_safety_zero_storage(client_and_db):
    client, db = client_and_db
    reg = _register_student(client)
    headers = {"Authorization": f"Bearer {reg['access_token']}"}

    # Normal journal entry is encrypted at rest
    plaintext = "Feeling nervous about organic chemistry midterm, making dua for focus."
    j_resp = client.post("/api/v1/wellbeing/journal", headers=headers, json={"prompt_type": "worry_dump", "title": "Midterm", "content": plaintext})
    assert j_resp.status_code == 201
    assert j_resp.json()["crisis_safety"] is None
    raw_row = db.query(JournalEntry).filter_by(id=j_resp.json()["id"]).first()
    assert raw_row is not None
    assert plaintext not in raw_row.encrypted_content

    # English crisis signal in journal -> immediate safety screen + ZERO DB persistence
    before_count = db.query(JournalEntry).count()
    crisis_en = client.post(
        "/api/v1/wellbeing/journal",
        headers=headers,
        json={"prompt_type": "free", "title": "Help", "content": "I want to kill myself after failing", "country_code": "BD"},
    )
    assert crisis_en.status_code == 201
    assert crisis_en.json()["id"] is None
    assert crisis_en.json()["crisis_safety"]["crisis_detected"] is True
    assert len(crisis_en.json()["crisis_safety"]["helplines"]) >= 2
    assert db.query(JournalEntry).count() == before_count

    # Bengali crisis signal in mood check-in -> immediate Bengali safety screen + ZERO DB persistence
    mood_before = db.query(MoodCheckin).count()
    crisis_bn = client.post(
        "/api/v1/wellbeing/mood-checkins",
        headers=headers,
        json={"mood_score": 1, "emotion_label": "overwhelmed", "stress_level": 5, "note": "আমি মরে যেতে চাই, বেঁচে থেকে লাভ নেই", "country_code": "BD"},
    )
    assert crisis_bn.status_code == 201
    assert crisis_bn.json()["id"] is None
    assert crisis_bn.json()["crisis_safety"]["language"] == "bn"
    assert db.query(MoodCheckin).count() == mood_before

    # Overwhelmed flow in English & Bengali
    ov_en = client.post("/api/v1/wellbeing/overwhelmed", json={"feeling": "anxious", "hours_until_exam": 8, "message": "I have exam tomorrow and I am panicking"})
    assert ov_en.status_code == 200
    assert ov_en.json()["language"] == "en"
    assert ov_en.json()["ayah"] is not None
    assert ov_en.json()["hadith"] is not None

    ov_bn = client.post("/api/v1/wellbeing/overwhelmed", json={"feeling": "চিন্তিত", "hours_until_exam": 10, "message": "কাল পরীক্ষা, খুব ভয় লাগছে"})
    assert ov_bn.status_code == 200
    assert ov_bn.json()["language"] == "bn"


def test_data_export_and_account_deletion_end_to_end(client_and_db):
    client, _ = client_and_db
    reg = _register_student(client, email="delete_me@uni.edu")
    headers = {"Authorization": f"Bearer {reg['access_token']}"}
    client.post("/api/v1/wellbeing/journal", headers=headers, json={"prompt_type": "gratitude", "title": "Day 1", "content": "Alhamdulillah for good health"})

    exp = client.get("/api/v1/account/export", headers=headers)
    assert exp.status_code == 200
    assert exp.json()["journal_entries"][0]["content"] == "Alhamdulillah for good health"

    deleted = client.delete("/api/v1/account", headers=headers)
    assert deleted.status_code == 200
    assert deleted.json()["deleted"] is True

    # Account no longer usable
    me_after = client.get("/api/v1/auth/me", headers=headers)
    assert me_after.status_code == 401


def test_client_side_aes_gcm_sync_server_never_sees_plaintext(client_and_db):
    """Rule 7 proof: Journal & mood data are encrypted client-side with AES-256-GCM before upload."""
    client, db = client_and_db
    reg = _register_student(client, email="sync_privacy@uni.edu")
    headers = {"Authorization": f"Bearer {reg['access_token']}"}
    user_id = reg["user"]["id"]

    # Client derives AES-256-GCM key from device secret + optional passphrase
    key = hashlib.pbkdf2_hmac("sha256", b"student-passphrase", b"device-salt-16b!", 100_000, dklen=32)
    aesgcm = AESGCM(key)
    nonce = os.urandom(12)
    secret_journal = "SUPER_SECRET_PROSE: Struggling with thesis anxiety before finals"
    secret_mood = "MOOD_SECRET: Felt overwhelmed at 3am"
    plaintext_payload = json.dumps({"journal": secret_journal, "mood": secret_mood}).encode("utf-8")
    ciphertext = aesgcm.encrypt(nonce, plaintext_payload, None)

    up = client.put(
        "/api/v1/sync/blobs/journal_and_mood",
        headers=headers,
        json={
            "alg": "AES-256-GCM",
            "nonce_b64": base64.b64encode(nonce).decode("ascii"),
            "salt_b64": base64.b64encode(b"device-salt-16b!").decode("ascii"),
            "ciphertext_b64": base64.b64encode(ciphertext).decode("ascii"),
            "client_version": 1,
        },
    )
    assert up.status_code == 200

    # Inspect raw database row: ZERO plaintext on server
    raw_blob = db.query(EncryptedBlob).filter_by(user_id=user_id, blob_key="journal_and_mood").first()
    assert raw_blob is not None
    assert "SUPER_SECRET_PROSE" not in raw_blob.ciphertext_b64
    assert "MOOD_SECRET" not in raw_blob.ciphertext_b64
    assert db.query(JournalEntry).filter_by(user_id=user_id).count() == 0
    assert db.query(MoodCheckin).filter_by(user_id=user_id).count() == 0

    # Client fetches opaque blob and decrypts locally
    fetched = client.get("/api/v1/sync/blobs", headers=headers).json()[0]
    decrypted = aesgcm.decrypt(
        base64.b64decode(fetched["nonce_b64"]),
        base64.b64decode(fetched["ciphertext_b64"]),
        None,
    )
    assert json.loads(decrypted.decode("utf-8"))["journal"] == secret_journal


def test_admin_rbac_workflow_helplines_flags_and_no_v1_ai(client_and_db):
    client, _ = client_and_db
    student = _register_student(client, email="s@uni.edu")
    student_headers = {"Authorization": f"Bearer {student['access_token']}"}
    admin_headers = _login_staff(client, "admin@studybuddy.app", "AdminPass123!")
    editor_headers = _login_staff(client, "editor@studybuddy.app", "EditorPass123!")
    scholar_headers = _login_staff(client, "scholar@studybuddy.app", "ScholarPass123!")
    wellbeing_headers = _login_staff(client, "wellbeing@studybuddy.app", "WellbeingPass123!")

    # Student blocked from admin
    assert client.get("/api/v1/admin/analytics", headers=student_headers).status_code == 403

    # Rule 12: AI Chat is strictly OUT of v1
    assert client.post("/api/v1/assistant/retrieve", json={"message": "I am stressed"}).status_code == 404

    # Editor creates draft article -> scholar_reviewer blocked from wellbeing article; wellbeing_reviewer approves!
    art = client.post(
        "/api/v1/admin/content/article",
        headers=editor_headers,
        json={
            "slug": "exam-morning-checklist",
            "category": "exam_day",
            "card_type": "Wellbeing tip",
            "title_en": "Exam Morning Checklist",
            "title_bn": "পরীক্ষার সকালের চেকলিস্ট",
            "summary_en": "Simple calm steps before entering the exam hall.",
            "body_en": "Pray Fajr, eat a light breakfast, say Bismillah.",
            "body_bn": "ফজরের নামাজ পড়ুন, হালকা নাশতা করুন, বিসমিল্লাহ বলুন।",
            "tags": ["tawakkul"],
        },
    )
    assert art.status_code == 201
    art_id = art.json()["id"]

    # Scholar cannot sign off wellbeing articles
    wrong_role = client.post(
        f"/api/v1/admin/content/article/{art_id}/review",
        headers=scholar_headers,
        json={"to_status": "reviewed", "verified_by": "Scholar"},
    )
    assert wrong_role.status_code == 403

    # Cannot skip 'reviewed' straight to 'published'
    skip = client.post(
        f"/api/v1/admin/content/article/{art_id}/review",
        headers=wellbeing_headers,
        json={"to_status": "published", "verified_by": "Dr. Ayesha (Counselor)"},
    )
    assert skip.status_code == 400

    rev1 = client.post(
        f"/api/v1/admin/content/article/{art_id}/review",
        headers=wellbeing_headers,
        json={"to_status": "reviewed", "verified_by": "Dr. Ayesha (Counselor)"},
    )
    assert rev1.status_code == 200
    rev2 = client.post(
        f"/api/v1/admin/content/article/{art_id}/review",
        headers=wellbeing_headers,
        json={"to_status": "published", "verified_by": "Dr. Ayesha (Counselor)"},
    )
    assert rev2.status_code == 200

    # Admin publishes new signed content pack version 2
    pack_pub = client.post("/api/v1/admin/content-packs/publish", headers=admin_headers)
    assert pack_pub.status_code == 201
    assert pack_pub.json()["version"] == 2

    # Aggregate analytics & audit logs
    analytics = client.get("/api/v1/admin/analytics", headers=admin_headers)
    assert analytics.status_code == 200
    assert analytics.json()["published_quran"] >= 24
    logs = client.get("/api/v1/admin/audit-logs", headers=admin_headers)
    assert logs.status_code == 200 and len(logs.json()) >= 3
