# Study Buddy REST API Reference (API.md)

Base URL (local): `http://localhost:8000`
Interactive OpenAPI Docs: `http://localhost:8000/docs`
Machine-readable OpenAPI JSON: `docs/openapi.json` (generated in Stage 2/5)

> This document is populated alongside the FastAPI endpoints in Stage 2 and verified against the live OpenAPI schema.

## Core Endpoint Groups
- `/health` — Service health and database connectivity check
- `/api/v1/auth/*` — Register, login, refresh token, logout, current user
- `/api/v1/profile` — Student profile, exam preferences, language, niyyah & "why I study"
- `/api/v1/account/export` & `DELETE /api/v1/account` — Full JSON export & permanent deletion
- `/api/v1/content/*` — Daily rotating ayah/hadith/dua, library search & topic filter, duas hub, articles, favorites (strictly `published` only)
- `/api/v1/planner/*` — Subjects, topics, exams, prayer-aware & Ramadan weekly plan generation, rescheduling, missed-session recovery, spaced revision
- `/api/v1/focus/*` — Pomodoro sessions, gentle streaks, weekly reflection, badges
- `/api/v1/wellbeing/*` — Mood check-ins & trends, "I feel overwhelmed" flow, encrypted journal CRUD (with crisis safety gate), checklists, helplines by country
- `/api/v1/assistant/retrieve` — Optional feature-flagged (`ai_assistant_enabled=false`) retrieval-only Quran/Hadith helper with crisis safety gate
- `/api/v1/admin/*` — RBAC-protected content CRUD, review workflow (`draft -> reviewed -> published`), audit logs, helpline editor, feature flags, anonymous aggregate analytics
