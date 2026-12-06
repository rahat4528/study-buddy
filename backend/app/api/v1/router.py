from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import admin, auth, content, focus, planner, profile, sync, wellbeing

# Rule 9: AI chat is strictly OUT of v1 (no assistant router mounted).
api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(profile.router)
api_router.include_router(content.router)
api_router.include_router(planner.router)
api_router.include_router(focus.router)
api_router.include_router(wellbeing.router)
api_router.include_router(sync.router)
api_router.include_router(admin.router)
