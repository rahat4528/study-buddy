# System Architecture (ARCHITECTURE.md)

## High-Level Overview
Study Buddy uses a clean three-tier architecture designed for **offline resilience**, **content authenticity**, and **student privacy**:

```mermaid
flowchart LR
    Mobile["Flutter Mobile App\n(Offline-first, Hive AES-256,\nAdhan Prayer Calc, l10n+RTL)"]
    API["FastAPI Backend\n(JWT Auth, RBAC, Fernet Journal\nEncryption, Crisis Detector)"]
    DB[("PostgreSQL 16\n(20+ Normalized Tables,\nAlembic Migrations)")]
    Admin["Next.js Admin Panel\n(Content CRUD, Review Workflow,\nHelplines, Aggregate Analytics)"]

    Mobile <-->|"Optional Sync / Content Updates\n(HTTPS + JWT)"| API
    Admin <-->|"RBAC Admin REST API\n(HTTPS + JWT)"| API
    API <--> DB
```

## Key Architectural Guarantees
1. **Verified Content Gate**:
   - `content/scripts/fetch_verified_content.py` -> `content/seed/*.json` -> `content/scripts/validate_content.py` -> DB (`quran_items`, `hadith_items`, `dua_items`, `articles`).
   - All student-facing API queries enforce `.where(Model.status == "published")`. Draft or merely reviewed content is structurally inaccessible to students.
2. **Offline-First Mobile Architecture**:
   - Verified seed content, duas, advice articles, checklists, and international helplines are bundled locally in `mobile/assets/seed/` and cached in Hive.
   - Study planner, Pomodoro timer, prayer time calculation (`adhan`), mood check-ins, encrypted journal, and crisis detection work with **zero network connectivity**.
   - When a user signs in, local changes can sync with the FastAPI backend.
3. **Defense-in-Depth Crisis Safety**:
   - Crisis detection executes locally in Dart (`lib/core/safety/crisis_detector.dart`) and server-side in Python (`backend/app/services/crisis_detector.py`).
   - Crisis text is short-circuited before persistence on both client and server.
4. **Prayer-Aware Study Planning**:
   - Mobile computes exact daily prayer windows (Fajr, Dhuhr/Jumuah, Asr, Maghrib, Isha) + optional Ramadan windows (Suhoor, Iftar, Taraweeh) offline.
   - The weekly plan generator schedules study blocks around those blocked intervals, supports spaced revision and missed-session recovery, and never transmits GPS coordinates to the backend.
