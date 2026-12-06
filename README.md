# Study Buddy — Exam Support for Muslim Students

An offline-first Islamic study and wellbeing app for Muslim students under exam pressure, grounded in verified **Tanzil Uthmani Quran** verses and **Sahih al-Bukhari & Sahih Muslim** hadiths.

> **Disclaimer:** Study Buddy provides study organization and general wellbeing support only — **not** medical diagnosis, therapy, or religious rulings (fatwas). For religious rulings, consult a qualified scholar.

---

## Key Highlights

- **Verified Scripture Only:** `60` Quran ayahs, `40` Sahih Bukhari/Muslim hadiths (dual numbering + references), `30` duas, and `30` practical study/wellbeing tip cards — `draft -> reviewed -> published` workflow, no AI-generated religious text.
- **Prayer-Aware Planner:** Offline `adhan` prayer schedule with minute offsets, Ramadan windows, and automatic Eid-free days.
- **Crisis Safety & Privacy:** Bilingual (English / Bengali) crisis detection triggers a calm Safety Screen with trusted contact call/SMS and country helplines. Encrypted local journals, full export, delete-all, zero ads/trackers, and strict local-only mode for users under 13.
- **Multilingual & Connected (Release 2):** Full `en`, `bn`, `ar`, and `ur` localization (RTL for Arabic/Urdu), opt-in client-side AES-256-GCM sync, signed content packs, and Next.js RBAC Admin Panel.

## Tech Stack & Structure

| Part | Stack | Directory |
| --- | --- | --- |
| **Mobile App** | Flutter, Riverpod, GoRouter, Hive (AES-256), `adhan` | [mobile/](mobile/) |
| **Backend API** | FastAPI, PostgreSQL / SQLite, SQLAlchemy, Alembic | [backend/](backend/) |
| **Admin Panel** | Next.js, TypeScript, Tailwind CSS, Playwright | [admin/](admin/) |
| **Content & Scripts** | Tanzil Uthmani + Hadith API JSON, SHA-256 checksums, CSV/PDF export | [content/](content/) |
| **Documentation** | Architecture, API, Safety, Privacy, Review Plan | [docs/](docs/) |

## Quick Start

### Option 1: Docker Compose (Backend + Admin + Postgres)
```bash
docker-compose up --build
```
- API: `http://localhost:8000/docs` | Admin: `http://localhost:3000`

### Option 2: Run Manually
```bash
# 1. Validate seed content
python content/scripts/validate_content.py

# 2. Backend API
cd backend && python -m venv .venv
pip install -r requirements.txt && alembic upgrade head
python ../content/scripts/import_seed.py
uvicorn app.main:app --reload

# 3. Admin Panel (in another terminal)
cd admin && npm install && npm run dev

# 4. Mobile App
cd mobile && flutter pub get && flutter run
```

## Release Status

- [x] **Release 1 (Offline Mobile):** Foundation, verified starter pack, onboarding & `<13` local mode, prayer planner, Pomodoro, encrypted journal, safety flow, data export & delete-all ([PROGRESS.md](docs/PROGRESS.md)).
- [x] **Release 2 (Connected):** FastAPI backend, signed content packs, client-side AES-256-GCM sync, RBAC Admin Panel, Arabic & Urdu RTL UI, security hardening & release configs.

## Documentation

- [Build Progress](docs/PROGRESS.md) | [Architecture](docs/ARCHITECTURE.md) | [API Reference](docs/API.md)
- [Content Sources](docs/CONTENT_SOURCES.md) | [Review Plan](docs/REVIEW_PLAN.md) | [Content Style](docs/CONTENT_STYLE.md)
- [Safety Protocol](docs/SAFETY.md) | [Privacy Policy](docs/PRIVACY.md) | [Release Checklist](docs/RELEASE_CHECKLIST.md)

> **Before Public Launch:** Qualified scholar and wellbeing sign-off ([SCHOLAR_REVIEW_CHECKLIST.md](docs/SCHOLAR_REVIEW_CHECKLIST.md)), country helpline verification, production secrets, and CI setup ([infra/github-actions-ci.yml](infra/github-actions-ci.yml)) are still required.

## Contributors
- [@rahat4528](https://github.com/rahat4528)
