# Study Buddy Build Progress (PROGRESS.md)

## Status Summary
Aligning repository to the complete v1 specification:
- Enforcing strict SHA-256 source checksums (`content/checksums.json`) in `validate_content.py`
- Storing explicit Hadith numbering systems (Bukhari: Fath al-Bari; Muslim: Muhammad Fu'ad Abd al-Baqi) + `sunnah.com` `book:hadith` reference + translator attribution
- Using strictly accurate general Dua labels (`for_increase_in_knowledge`, `for_ease_in_difficulty`, `for_anxiety_and_worry`, `for_reliance_on_allah`, `before_beginning_work`)
- Adding server `content_packs` (signed + checksummed) and `encrypted_blobs` (client-side AES-GCM encrypted mood & journal sync)
- Removing generative/chat AI endpoint from v1 (Rule 9)
- Updating Flutter app (`Need support now?` everywhere, DB-fetched helplines + generic emergency fallback, AES-GCM sync encryption, Hijri Ramadan detection, local-only self-confirmation) and Next.js Admin Panel

## Phase Checklist
- [x] Phase 0 - Foundation (checksum manifest `content/checksums.json`, dual Hadith numbering `Fath al-Bari` / `Abd al-Baqi` + `sunnah.com` ref, accurate general Dua labels, translator attribution)
- [ ] Phase 1 - Core MVP (upgrading translator attribution & local-only self-confirmation)
- [ ] Phase 2 - Study Planner and Focus (adding Hijri Ramadan auto-detection & Android 13+ permission handling)
- [ ] Phase 3 - Stress and Emotional Support (upgrading "Need support now?" button, DB-only helplines + generic fallback)
- [ ] Phase 4 - Motivation and Polish
- [x] Phase 5 (Backend Sync & Pack API) - `content_packs` signed/checksummed updates, `encrypted_blobs` client-side AES-256-GCM sync, v1 AI removed
- [ ] Phase 6 - Hardening
- [ ] Phase 7 - Release
- [ ] Phase 8 - Backlog

## Next Step
Upgrade Flutter mobile app (AES-GCM client-side sync, content-pack checksum verifier, "Need support now?" button, DB-fetched helplines + generic fallback, Hijri Ramadan detection, Android 13+ permissions, translator/numbering system in UI & About) and Next.js Admin Panel.
