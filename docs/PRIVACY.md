# Privacy & Data Protection Policy (PRIVACY.md)

## Core Privacy Principles
1. **Data Minimization**: Collect only what is strictly necessary to provide study planning and optional sync.
2. **Offline-First & Guest Mode**: Students can use the entire app (content, planner, Pomodoro, mood check-in, encrypted journal, prayer times) without creating an account.
3. **No Location Tracking**: Prayer times are computed 100% offline on the device using the astronomical `adhan` library. GPS coordinates or city locations are **never** sent to the backend server.
4. **Zero Ads & Zero Trackers**: No ad SDKs, no third-party analytics SDKs, no data brokers, no selling or sharing student data.
5. **No Religion Verification**: Onboarding asks only for a simple self-confirmation that the app is built for Muslim students. No religious affiliation proof or sensitive demographic records are collected.

## Encryption at Rest
- **Server-Side (PostgreSQL)**: All `journal_entries` content and prompt responses are encrypted before database persistence using **Fernet authenticated encryption** (AES-128-CBC + HMAC-SHA256). Raw journal prose never touches the database unencrypted.
- **Client-Side (Mobile)**: Local journal entries stored in Hive use **`HiveAesCipher` (AES-256)** with keys stored via platform secure storage.
- **Admin Isolation**: Admin analytics endpoints expose **only anonymous aggregate metrics** (total active users, popular content topics, content workflow counts). Administrators have **zero** access to individual journal entries or individual mood check-ins.

## Student Rights: Data Export & Account Deletion
- **Full Data Export**: Available via `GET /api/v1/account/export` and in Mobile **Settings -> Export My Data**. Returns a complete, portable JSON bundle of the student's profile, subjects, exams, plan items, study sessions, mood check-ins, decrypted journal entries (authenticated to the owner only), favorites, and reflections.
- **Complete Account Deletion**: Available via `DELETE /api/v1/account` and in Mobile **Settings -> Delete Account**. Permanently cascades and deletes the user record and all associated personal data from the server (and wipes local Hive storage on device).
