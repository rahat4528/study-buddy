# Privacy & Local-First Data Protection Policy (PRIVACY.md)

## Core Privacy Principles
1. **Local-First by Default**: Mood check-ins, private journal entries, study plans, subjects, exams, favorites, and the Muslim-student onboarding self-confirmation stay **strictly on the student's device** by default.
2. **Never Verified & Never Sent**: The onboarding self-confirmation is stored on the device only—never sent to the backend server and never verified.
3. **No Location Upload**: Prayer times and Hijri Ramadan dates are computed 100% offline on the device using the `adhan` library. GPS/city coordinates are **never** sent to the server.
4. **Zero Ads & Zero Trackers**: No ad SDKs, no third-party analytics SDKs, no selling or sharing student data.

## End-to-End Client-Side Encryption for Opt-In Cloud Sync
- Optional cloud sync is **opt-in** and requires an account.
- Before any journal or mood data is uploaded to `/api/v1/sync/blobs`, the mobile app encrypts it **on the device using AES-256-GCM** with a key stored in the platform device keystore (optionally combined with a user-chosen sync passphrase via PBKDF2-SHA256).
- The backend `encrypted_blobs` table stores **only opaque ciphertext, nonce, and salt**. The server **never** receives or can decrypt plaintext journal or mood data (verified by automated tests).
- Admin analytics endpoints expose **only anonymous aggregate counts** (registered accounts, signed content packs, popular content topics).

## Data Export & Account Deletion
- **Full Data Export**: Available in Mobile **Settings -> Export My Data (JSON)** and `GET /api/v1/account/export`.
- **Complete Account Deletion**: Available in Mobile **Settings -> Delete Account & Data** and `DELETE /api/v1/account`, permanently deleting the account, refresh tokens, and all synced `encrypted_blobs` from the server as well as wiping local device storage.
