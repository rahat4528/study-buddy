# Production Release Checklist & Store Assets (Phase 7)

## 1. Infrastructure, Backups & Monitoring
- **Backend & PostgreSQL**: Deploy via `render.yaml` (`study-buddy-api` + `study-buddy-db`). Enable Render automated daily PostgreSQL snapshots + point-in-time recovery.
- **Admin Panel**: Deploy `admin/` to Vercel (`admin/vercel.json`) with `NEXT_PUBLIC_API_URL` pointing to production FastAPI HTTPS URL.
- **Secrets to Rotate Before Launch**:
  1. `JWT_SECRET_KEY` (64+ random bytes)
  2. `JOURNAL_ENCRYPTION_KEY` (fresh `Fernet.generate_key()`)
  3. Staff passwords (`admin`, `content_editor`, `reviewer`) — delete or rotate dev bootstrap credentials immediately.
- **Monitoring**: Configure uptime monitor (BetterStack / UptimeRobot) on `GET /health` (1-minute interval, alerts on non-200). Never log request bodies on `/wellbeing/*`.

## 2. Signed Android Release Build
1. Create an upload keystore:
   ```bash
   keytool -genkey -v -keystore mobile/android/app/upload-keystore.jks -keyalg RSA -keysize 2048 -validity 10000 -alias studybuddy
   ```
2. Copy `mobile/android/key.properties.example` to `mobile/android/key.properties` with real keystore passwords (gitignored).
3. Build App Bundle & split APKs:
   ```bash
   cd mobile
   flutter build appbundle --release --dart-define=API_URL=https://api.yourdomain.com
   flutter build apk --release --split-per-abi --dart-define=API_URL=https://api.yourdomain.com
   ```

## 3. Play Store & App Store Listing Copy
- **App Name**: Study Buddy — Muslim Student Support
- **Short Description**: Prayer-aware study planner, Pomodoro focus, and calm Quran & Sahih Hadith support for exams.
- **Full Description**:
  Study Buddy helps Muslim university and college students navigate exam stress with balance and peace of mind.
  - **Daily Verified Reminders**: Rotating Quran verses (Tanzil Uthmani) and authentic Hadith (Sahih al-Bukhari & Sahih Muslim only) with exact references.
  - **Prayer-Aware & Ramadan Planner**: Schedules study blocks around your 5 daily prayers and Jumuah (calculated 100% offline—no GPS uploaded).
  - **Focus & Stress Tools**: Gentle Pomodoro timer with auto-pause for prayer, breathing & 5-4-3-2-1 grounding, dhikr counter, and AES-256 encrypted journal.
  - **Safety First**: Instant calm support screen with local helplines if distress is detected. Not therapy or medical diagnosis.
- **Data Safety Disclosure**: Zero ads, zero third-party trackers, encrypted journals, full JSON export, and one-tap account deletion.
