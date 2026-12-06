# Architectural & Product Decisions (DECISIONS.md)

This file records every choice made where the specification allowed flexibility.

## 1. Repository Root Layout
- **Decision**: Place the repository root directly in the active workspace (`README.md`, `docs/`, `mobile/`, `backend/`, `admin/`, `content/`, `docker-compose.yml`, `.github/workflows/ci.yml`) rather than adding a redundant nested `study-buddy/` subdirectory.
- **Reason**: Standard GitHub repository convention (`mahdiebene/study-buddy`) so CI workflows, Docker Compose, and IDE tooling work cleanly at the workspace root.

## 2. Verified Islamic Content Sources & Authenticity Pipeline
- **Decision**: Fetch all Quranic Arabic text verbatim from **Tanzil Uthmani** via `api.alquran.cloud` (`quran-uthmani`), with verified translations (`en.sahih` Sahih International, `bn.bengali` Muhiuddin Khan, `ur.jalandhry` Fateh Muhammad Jalandhry). Fetch all Hadith text verbatim from **`fawazahmed0/hadith-api`** (Sunnah.com-aligned **Sahih al-Bukhari** and **Sahih Muslim** in Arabic, English, Bengali, and Urdu).
- **Decision on Duas**: Every seed Dua is sourced verbatim from either the verified Tanzil Uthmani Quran dataset or verified Sahih al-Bukhari / Sahih Muslim Hadith dataset—zero religious Arabic text is hand-typed or AI-generated.
- **Workflow Status of Seed Content**: Seed records are tagged with `status: "published"` ONLY in local dev/demo seed with an explicit `verified_by: "PENDING_SCHOLAR_FINAL_REVIEW (Automated Source Verification)"` marker AND a `scholar_review_required: true` audit note. In production deployment, the importer supports `--as-draft` (default for production) so a qualified Islamic scholar approves and publishes every item through the Admin Panel before public launch (see `docs/SCHOLAR_REVIEW_CHECKLIST.md`).

## 3. Mobile Offline Storage & Encryption
- **Decision**: Use **Hive** (`hive` + `hive_flutter`) with `HiveAesCipher` for encrypted local journal storage and `flutter_secure_storage` (with a safe fallback for headless unit tests) for local key management.
- **Reason**: Hive is lightweight (keeps Android APK small), pure Dart (no native C++ binary bloat like Isar's `libisar.so` on low-end Android phones), and supports built-in AES-256 encryption for journal entries.

## 4. Offline Prayer Times Calculation
- **Decision**: Use the standard **`adhan`** Dart package (Astronomical prayer time calculation library by Batoul Apps) purely on-device.
- **Privacy Guarantee**: Latitude/longitude or city coordinates are stored strictly locally on the student's device and are NEVER sent to the backend API. The backend weekly planner accepts optional time windows (prayer blocked intervals) rather than raw GPS coordinates.

## 5. Backend Database & Testing Strategy
- **Decision**: Use **PostgreSQL 16** in Docker/production and **SQLAlchemy 2.0 + Alembic** with database-agnostic column types (`String(36)` UUIDs, `JSON`) so tests can run rapidly on both SQLite in-memory and PostgreSQL in CI without sacrificing Postgres performance or indexes.
- **Encryption at Rest**: Encrypt all `journal_entries.encrypted_content` and `encrypted_prompt` fields using `cryptography.fernet.Fernet` (AES-128-CBC with HMAC-SHA256 authenticated encryption) using a server-configured `JOURNAL_ENCRYPTION_KEY` environment variable, never storing plaintext journal prose in the database.

## 6. Crisis Safety Detection (Zero-Storage Policy)
- **Decision**: Run deterministic, auditable keyword/phrase crisis detection in both **English** and **Bengali** (Unicode Bengali script + common Banglish/transliterated phrases) on both the Flutter client (works 100% offline, instant response) AND the FastAPI backend (defense in depth).
- **Privacy & Safety**: When a crisis signal is detected on the backend or client, the journal/check-in text is **NOT** persisted to the database and **NOT** logged. Instead, an immediate HTTP `200` (with `crisis_detected: true` + country helpline payload) or local Safety Screen modal is presented calmly.

## 7. Authentication & Guest Mode
- **Decision**: Mobile app works 100% offline as a guest without creating an account. Optional account registration uses email + Argon2/PBKDF2-SHA256 hashed password (via `passlib`/`hashlib` scrypt/bcrypt-safe implementation) with short-lived JWT access tokens (30 min) and revocable refresh tokens (14 days).
- **Admin RBAC**: Separate role enum (`student`, `content_editor`, `reviewer`, `admin`). Only `reviewer` and `admin` can transition content to `reviewed` or `published`; `content_editor` can create/edit `draft` items; `admin` manages helplines, feature flags, and users.

## 8. Admin Panel Stack & Testing
- **Decision**: Next.js 15+ (App Router) + TypeScript + Tailwind CSS, communicating with the FastAPI backend via authenticated REST calls, tested end-to-end with **Playwright**.

## 9. AI Chat Excluded from v1 & Local-First Encrypted Sync
- **Decision (Rule 9)**: Generative AI chat is **completely excluded from v1** (documented only in `docs/POST_LAUNCH_BACKLOG.md` as a potential retrieval-only future feature). No generative AI endpoint or feature exists in v1.
- **Decision (Rule 7 — Local-First + Client-Side AES-GCM Sync)**: Mood check-ins and private journal entries stay strictly on the student's device by default. When a student opts into cloud sync, the mobile app encrypts journal/mood payloads **on the device with AES-256-GCM** (using a device keystore key + optional user passphrase via PBKDF2) before uploading to `POST/PUT /api/v1/sync/blobs`. The server stores only opaque ciphertext in `encrypted_blobs` and never sees plaintext.
- **Decision (Rule 3 & 8 — Dua Labels & Audio)**: All Duas use strictly accurate general labels (`before_beginning_work`, `for_increase_in_knowledge`, `for_ease_in_difficulty`, `for_anxiety_and_worry`, `for_reliance_on_allah`). Because external recitation audio licenses could not be independently confirmed for commercial/app redistribution, v1 ships without bundled audio (`audio_duas_enabled = false`).
- **Decision (Rule 6 — DB-Only Helplines)**: No helpline phone numbers are hardcoded in Flutter application code. Helplines are stored in PostgreSQL per country, editable via the Admin Panel, synced to the device cache when online, and always accompanied by a generic *"Contact your local emergency services right now"* fallback.
- **Decision (Signed Versioned Content Packs)**: The backend publishes versioned `content_packs` with a SHA-256 checksum and HMAC-SHA256 signature so the mobile app verifies every pack before applying offline updates.
- **Decision (Pure-Python Printable Reviewer PDF)**: To keep backend/tooling dependencies lightweight and offline-capable, `content/scripts/export_reviewer_pack.py` generates both a UTF-8 CSV sign-off sheet and a valid, zero-dependency printable PDF summary (`content/reviewer_pack/reviewer_pack.pdf`) for scholar and counselor reviewers.
- **Decision (Release 1 vs Release 2 Separation)**: Mobile app starts fully functional offline (Release 1: English + Bengali UI, bundled starter pack of 60 ayahs, 40 hadiths, 30 duas, 30 study/wellbeing tip cards, data-driven helplines JSON, trusted contact, age band `<13` local-only enforcement). Release 2 adds FastAPI sync, Arabic/Urdu RTL UI, and Next.js Admin Panel with separate `scholar_reviewer` and `wellbeing_reviewer` roles.
