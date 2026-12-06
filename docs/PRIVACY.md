# Privacy, Minors & Play Store Data Safety (PRIVACY.md)

## Core Privacy Principles
1. **Local-First by Default (Release 1 = 100% Offline)**:
   - Self-confirmation, age band, trusted contact, mood check-ins, private journal entries, study plans, subjects, exams, and favorites stay **strictly on the student's device** by default.
   - The self-confirmation ("app is for Muslim students"), age band, and personal answers are **never** sent to any server and **never** verified.
2. **Protection for Minors (Rule 10)**:
   - Onboarding asks once for age band (`under_13`, `13_to_17`, `18_plus`), stored on device only.
   - **Under 13**: Strictly local-only mode. Cloud account creation, cloud sync, and analytics are completely disabled.
   - **13+**: Optional cloud account and opt-in encrypted sync in Release 2.
3. **No Location Upload**: Prayer times and Hijri Ramadan/Eid dates are computed 100% offline on the device using `adhan` and Hijri conversion. Coordinates are never transmitted.
4. **Zero Ads & Zero Trackers**: No ad SDKs, no third-party analytics SDKs, no selling student data.

## Client-Side End-to-End Encryption (Release 2 Sync)
- Before uploading to `/api/v1/sync/blobs`, journal and mood data is encrypted **on the device using AES-256-GCM** with a device keystore key + optional user passphrase (PBKDF2-HMAC-SHA256).
- The `encrypted_blobs` table stores only opaque ciphertext, nonce, and salt; the server never sees plaintext (verified by automated test).

## Data Export & Deletion
- **Release 1**: Full JSON export and one-tap **Delete All Data** in Settings.
- **Release 2**: Full JSON export + permanent **Delete Account & Cloud Data** (`DELETE /api/v1/account`).

---

## Google Play Store Data Safety Form Answers (Prepared)
| Question | Study Buddy Answer |
| --- | --- |
| Does your app collect or share any of the required user data types? | **Release 1**: No (100% offline). **Release 2 (13+ opt-in sync only)**: Yes, optional Account Info (Email) and encrypted App Data blobs. |
| Is all user data encrypted in transit? | **Yes** (HTTPS / TLS 1.2+ for all Release 2 API calls). |
| Do you provide a way for users to request that their data is deleted? | **Yes** (in-app Settings -> Delete All Data / Delete Account). |
| Data shared with third parties? | **None** (0 third-party analytics, 0 ad networks, 0 data brokers). |
| Financial, Location, Health, Contacts, Photos collected by server? | **No** (Prayer location and Trusted Contact remain strictly on the user's device). |
| Children / Families Policy Compliance | Under-13 users stay strictly in local-only offline mode with zero accounts, zero sync, and zero telemetry. |
