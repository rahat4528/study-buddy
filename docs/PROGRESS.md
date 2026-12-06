# Study Buddy Build Progress (PROGRESS.md)

## Status Summary
- **Stage A (Content, Docs, Reviewer Pack)**: Complete and pushed (`f1f5b45`).
- **Stage B (Backend Models, Dual Reviewer Roles, Mood Filtering, Admin Portal)**: Complete and pushed (`dc935c4`).
- **Stage C (Flutter Mobile Release 1 & 2 Final Features, Verification, Contributors)**: Complete and ready for final release push.

## Phase Checklist
- [x] Phase 0 - Foundation: Repo, docs (`CONTENT_STYLE.md`, `REVIEW_PLAN.md`, `PRIVACY.md`, `DECISIONS.md`), checksum manifest (`content/checksums.json`), 60 Quran ayahs / 40 Bukhari & Muslim hadiths (incl. Bukhari 5678) / 30 Duas / 30 Tip cards, reviewer CSV & PDF pack, Alembic `0001`–`0003` migrations.
- [x] Phase 1 - Core MVP (Mobile): Age band (`under_13`/`13_to_17`/`18_plus`) & local-only `<13` enforcement, trusted contact on device, mood filter chips, `"Study tip"` / `"Wellbeing tip"` separation.
- [x] Phase 2 - Study Planner & Focus (Mobile): Prayer minute offsets, Eid-free days, calculated-estimate note, zero prayer-window overlap verified.
- [x] Phase 3 - Stress & Safety (Mobile): Trusted contact one-tap Call/SMS on SafetyScreen, data-file helplines offline (`assets/content/helplines.json`), mood-matched overwhelmed flow, all 3 crisis trigger paths tested (journal, mood check-in, overwhelmed flow).
- [x] Phase 4 - Motivation & Polish (Mobile): Anonymous `mailto:` feedback, Contributors section in `README.md`.
- [x] Phase 5 - Backend & Sync: FastAPI + PostgreSQL/SQLite, AES-256-GCM encrypted sync (`encrypted_blobs`), signed `content_packs`, `?mood=` filter, separate `scholar_reviewer` / `wellbeing_reviewer` RBAC.
- [x] Phase 6 - Admin Portal: Next.js RBAC portal supporting `admin`, `content_editor`, `scholar_reviewer`, `wellbeing_reviewer`, `card_type` badges, workflow transitions, signed pack publishing, Playwright E2E pass.
- [x] Phase 7 - Final Verification & Release Sign-off: `validate_content.py`, `pytest --cov=app --cov-fail-under=80`, `flutter analyze`, `flutter test --coverage`, final push.

## Known Issues / Manual Pre-Launch Items
1. Qualified Islamic scholar and wellbeing reviewer sign-off required before public launch (`docs/REVIEW_PLAN.md`, `docs/SCHOLAR_REVIEW_CHECKLIST.md`).
2. Local helpline phone numbers must be verified per target country (`docs/RELEASE_CHECKLIST.md`).
3. Production secrets (`JWT_SECRET_KEY`, `JOURNAL_ENCRYPTION_KEY`, Android upload keystore) must be provisioned.
4. GitHub OAuth token lacks `workflow` scope; CI workflow template lives at `infra/github-actions-ci.yml`.
