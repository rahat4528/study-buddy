# Security, Accessibility & Performance Hardening Audit (Phase 6)

## 1. OWASP & API Security Review
- **Authentication & Token Hygiene (API2)**: PBKDF2-SHA256 (310,000 iterations) password hashing, short-lived JWT access tokens (30m), revocable rotating refresh tokens.
- **Object-Level Authorization (API1 / BOLA)**: Every planner, focus, mood, journal, favorite, and profile query filters strictly by `user_id == current_user.id`. Verified by cross-user isolation tests.
- **RBAC Enforcement (API5)**: Admin endpoints enforce `require_roles(...)` (`student` gets `403`). Content cannot transition from `draft` directly to `published` without `reviewed`.
- **Rate Limiting & Headers (API4)**: `InMemoryRateLimiterMiddleware` caps requests per IP/minute (`429` on burst) and sets `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Referrer-Policy`.
- **Encryption at Rest**: Backend journals use Fernet (`AES-128-CBC + HMAC-SHA256`); mobile local journals use Hive `HiveAesCipher` (`AES-256`).
- **Crisis Safety Zero-Persistence**: Crisis inputs in English or Bengali short-circuit before database insertion or logging.

## 2. Accessibility Audit (Mobile & Admin)
- **Contrast**: Primary green `#1E6B4F` on `#FFFFFF` / `#F7F9F7` exceeds WCAG 2.1 AA contrast (`6.5:1`).
- **Touch Targets**: All `FilledButton` controls enforce minimum `48x48` logical pixels; navigation bar items and list tiles exceed `48dp`.
- **Dynamic Text Scaling & RTL**: `MediaQuery.textScaler` scales `0.9x–1.4x`; `Directionality` switches automatically to `TextDirection.rtl` for Arabic (`ar`) and Urdu (`ur`).

## 3. Low-End Android Performance & Offline Resilience
- **Small APK**: Pure-Dart Hive avoids native C++ database `.so` bloat; Android release build enables R8 code shrinking (`isMinifyEnabled = true`) and resource shrinking (`isShrinkResources = true`). Split-per-ABI (`flutter build apk --split-per-abi`) keeps downloads lean.
- **Weak/Zero Network**: Verified Quran, Hadith, Duas, Articles, Helplines, Prayer Times (`adhan`), Pomodoro, Mood Check-in, and Encrypted Journal work 100% offline. API sync uses short 5–6s timeouts with graceful fallback.
