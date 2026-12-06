# Study Buddy Build Progress (PROGRESS.md)

## Status Summary
All v1 phases (`Phase 0` through `Phase 7`) and Phase 8 backlog documentation are **COMPLETE** and verified by automated tests.

## Phase Checklist
- [x] Phase 0 - Foundation: Repo, CI, Docker, docs, checksum manifest (`content/checksums.json`), dual Hadith numbering (`Fath al-Bari` / `Muhammad Fu'ad Abd al-Baqi` + `sunnah.com` ref), accurate general Dua labels, translator attribution, Alembic `0001` + `0002` migrations.
- [x] Phase 1 - Core MVP: Onboarding (local-only Muslim student self-confirmation), localization & RTL (`en`/`bn`/`ar`/`ur`), guest mode & optional auth, daily rotating ayah/hadith/dua, library search & topic filters, favorites, settings.
- [x] Phase 2 - Study Planner and Focus: Subjects, topics, exam countdowns, prayer-aware weekly plan (0 overlaps verified), Hijri Ramadan auto-detection, Pomodoro with prayer auto-pause, streaks, Android 13+/iOS local notifications.
- [x] Phase 3 - Stress and Emotional Support: Mood check-in, breathing/grounding/dhikr tools, overwhelmed flow, local AES-256 encrypted journal, checklists, advice articles, bilingual English/Bengali crisis safety detection, `"Need support now?"` always visible, DB-only helplines + generic emergency fallback.
- [x] Phase 4 - Motivation and Polish: Niyyah & "why I study" cards, consistency badges, weekly reflection, share-as-image cards, audio feature-flagged off until recitation licensing confirmed.
- [x] Phase 5 - Sync and Admin: Opt-in client-side AES-256-GCM encrypted sync (`encrypted_blobs` — server never sees plaintext, proven by automated test), signed versioned `content_packs` with SHA-256 checksum verification, Next.js RBAC Admin Panel, review workflow, audit log, helpline editor, aggregate analytics.
- [x] Phase 6 - Hardening: 18/18 pytest tests (`87.72%` coverage), 8/8 Flutter tests + `flutter analyze` (0 issues), Playwright E2E pass, rate limiting, BOLA isolation, security headers, accessibility & low-end Android R8 shrink config.
- [x] Phase 7 - Release: `render.yaml`, `admin/vercel.json`, `docker-compose.yml`, `.env.example`, `key.properties.example`, `docs/RELEASE_CHECKLIST.md`, `docs/SCHOLAR_REVIEW_CHECKLIST.md`, `docs/USER_TESTING_CHECKLIST.md`, `docs/TERMS_AND_PRIVACY.md`.
- [x] Phase 8 - Backlog (documented in `docs/POST_LAUNCH_BACKLOG.md`).

## Known Issues / Manual Pre-Launch Items
1. Qualified Islamic scholar sign-off required before public launch (`docs/SCHOLAR_REVIEW_CHECKLIST.md`).
2. Local helpline phone numbers must be verified per target country (`docs/RELEASE_CHECKLIST.md`).
3. Production secrets (`JWT_SECRET_KEY`, `JOURNAL_ENCRYPTION_KEY`, Android upload keystore) must be provisioned.
4. GitHub OAuth token lacks `workflow` scope; CI workflow template lives at `infra/github-actions-ci.yml`.
