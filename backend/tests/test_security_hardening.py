from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR / "content" / "scripts"))

from import_seed import seed_database  # noqa: E402

from app.core.database import Base, get_db  # noqa: E402
from app.core.rate_limit import InMemoryRateLimiterMiddleware  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def isolated_client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    db = TestingSessionLocal()
    seed_database(db_session=db)

    def _override_db():
        yield db

    app.dependency_overrides[get_db] = _override_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    db.close()


def test_security_headers_present(isolated_client: TestClient):
    resp = isolated_client.get("/api/v1/content/daily")
    assert resp.status_code == 200
    assert resp.headers.get("x-content-type-options") == "nosniff"
    assert resp.headers.get("x-frame-options") == "DENY"


def test_cross_user_isolation_bola_protection(isolated_client: TestClient):
    r1 = isolated_client.post(
        "/api/v1/auth/register",
        json={"email": "usera@uni.edu", "password": "Password123!", "display_name": "A"},
    ).json()
    r2 = isolated_client.post(
        "/api/v1/auth/register",
        json={"email": "userb@uni.edu", "password": "Password123!", "display_name": "B"},
    ).json()

    h_a = {"Authorization": f"Bearer {r1['access_token']}"}
    h_b = {"Authorization": f"Bearer {r2['access_token']}"}

    # User A creates journal & subject
    j_a = isolated_client.post(
        "/api/v1/wellbeing/journal",
        headers=h_a,
        json={"prompt_type": "gratitude", "title": "Private", "content": "Only for User A"},
    ).json()
    s_a = isolated_client.post(
        "/api/v1/planner/subjects",
        headers=h_a,
        json={"name": "User A Secret Course"},
    ).json()

    # User B cannot list or delete User A's journal or subject
    b_journals = isolated_client.get("/api/v1/wellbeing/journal", headers=h_b).json()
    assert b_journals == []
    del_j = isolated_client.delete(f"/api/v1/wellbeing/journal/{j_a['id']}", headers=h_b)
    assert del_j.status_code == 404

    del_s = isolated_client.delete(f"/api/v1/planner/subjects/{s_a['id']}", headers=h_b)
    assert del_s.status_code == 404


def test_rate_limiter_enforces_429_when_burst_exceeded():
    from fastapi import FastAPI

    mini = FastAPI()
    mini.add_middleware(InMemoryRateLimiterMiddleware, requests_per_minute=3)

    @mini.get("/ping")
    def ping():
        return {"ok": True}

    c = TestClient(mini)
    for _ in range(3):
        assert c.get("/ping").status_code == 200
    assert c.get("/ping").status_code == 429


def test_invalid_inputs_rejected_safely(isolated_client: TestClient):
    # Invalid country/score/SQL-like payloads fail validation cleanly without 500
    reg = isolated_client.post(
        "/api/v1/auth/register",
        json={"email": "sec@uni.edu", "password": "Password123!", "display_name": "Sec"},
    ).json()
    h = {"Authorization": f"Bearer {reg['access_token']}"}

    bad_mood = isolated_client.post(
        "/api/v1/wellbeing/mood-checkins",
        headers=h,
        json={"mood_score": 99, "emotion_label": "anxious", "stress_level": 2},
    )
    assert bad_mood.status_code == 422

    # SQL injection attempt in search query returns safe 200 empty/filtered list, never 500
    sqli = isolated_client.get("/api/v1/content/library?q=' OR '1'='1")
    assert sqli.status_code == 200
