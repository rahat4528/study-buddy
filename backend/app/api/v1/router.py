from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import admin, assistant, auth, content, focus, planner, profile, wellbeing

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(profile.router)
api_router.include_router(content.router)
api_router.include_router(planner.router)
api_router.include_router(focus.router)
api_router.include_router(wellbeing.router)
api_router.include_router(assistant.router)
api_router.include_router(admin.router)
