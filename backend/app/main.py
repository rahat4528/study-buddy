from __future__ import annotations

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limit import InMemoryRateLimiterMiddleware

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Study Buddy API — Exam Support for Muslim Students. "
        "Verified Quran & Sahih Hadith content, prayer-aware study planning, "
        "encrypted journaling, and bilingual crisis safety support."
    ),
)

app.add_middleware(InMemoryRateLimiterMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/health", tags=["Health"])
def health_check(db: Session = Depends(get_db)) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ok", "service": settings.app_name}
