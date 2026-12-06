# Study Buddy REST API Reference (API.md)

- **Title**: Study Buddy API
- **Version**: 1.0.0
- **Base URL (local)**: `http://localhost:8000`
- **Interactive Swagger UI**: `http://localhost:8000/docs`
- **Machine-Readable OpenAPI Spec**: [docs/openapi.json](openapi.json)

## Endpoints

| Method | Path | Summary | Auth |
| --- | --- | --- | --- |
| `DELETE` | `/api/v1/account` | Delete My Account | Bearer JWT |
| `GET` | `/api/v1/account/export` | Export My Data | Bearer JWT |
| `GET` | `/api/v1/admin/analytics` | Get Aggregate Analytics | Bearer JWT |
| `GET` | `/api/v1/admin/audit-logs` | List Audit Logs | Bearer JWT |
| `POST` | `/api/v1/admin/content-packs/publish` | Admin Publish Content Pack | Bearer JWT |
| `POST` | `/api/v1/admin/content/article` | Create Article Draft | Bearer JWT |
| `POST` | `/api/v1/admin/content/dua` | Create Dua Draft | Bearer JWT |
| `POST` | `/api/v1/admin/content/hadith` | Create Hadith Draft | Bearer JWT |
| `POST` | `/api/v1/admin/content/quran` | Create Quran Draft | Bearer JWT |
| `GET` | `/api/v1/admin/content/{content_type}` | List All Content For Admin | Bearer JWT |
| `DELETE` | `/api/v1/admin/content/{content_type}/{content_id}` | Delete Content Item | Bearer JWT |
| `POST` | `/api/v1/admin/content/{content_type}/{content_id}/review` | Transition Content Status | Bearer JWT |
| `GET` | `/api/v1/admin/feature-flags` | List Feature Flags | Bearer JWT |
| `PATCH` | `/api/v1/admin/feature-flags/{key}` | Update Feature Flag | Bearer JWT |
| `GET` | `/api/v1/admin/helplines` | Admin List Helplines | Bearer JWT |
| `POST` | `/api/v1/admin/helplines` | Admin Create Helpline | Bearer JWT |
| `PATCH` | `/api/v1/admin/helplines/{helpline_id}` | Admin Update Helpline | Bearer JWT |
| `DELETE` | `/api/v1/admin/helplines/{helpline_id}` | Admin Delete Helpline | Bearer JWT |
| `POST` | `/api/v1/auth/login` | Login | Public / Optional |
| `POST` | `/api/v1/auth/logout` | Logout | Bearer JWT |
| `GET` | `/api/v1/auth/me` | Get Me | Bearer JWT |
| `POST` | `/api/v1/auth/refresh` | Refresh | Public / Optional |
| `POST` | `/api/v1/auth/register` | Register | Public / Optional |
| `GET` | `/api/v1/content/articles` | Get Articles | Public / Optional |
| `GET` | `/api/v1/content/daily` | Get Daily Content | Bearer JWT |
| `GET` | `/api/v1/content/duas` | Get Duas Hub | Public / Optional |
| `GET` | `/api/v1/content/favorites` | List Favorites | Bearer JWT |
| `POST` | `/api/v1/content/favorites` | Add Favorite | Bearer JWT |
| `DELETE` | `/api/v1/content/favorites/{content_type}/{content_id}` | Remove Favorite | Bearer JWT |
| `GET` | `/api/v1/content/library` | Get Library | Public / Optional |
| `GET` | `/api/v1/content/pack/latest` | Get Latest Content Pack | Public / Optional |
| `GET` | `/api/v1/focus/motivation` | Get Daily Motivation | Bearer JWT |
| `GET` | `/api/v1/focus/reflections` | List Reflections | Bearer JWT |
| `POST` | `/api/v1/focus/reflections` | Create Reflection | Bearer JWT |
| `GET` | `/api/v1/focus/sessions` | List Study Sessions | Bearer JWT |
| `POST` | `/api/v1/focus/sessions` | Log Study Session | Bearer JWT |
| `GET` | `/api/v1/focus/stats` | Get Focus Stats | Bearer JWT |
| `GET` | `/api/v1/planner/exams` | List Exams | Bearer JWT |
| `POST` | `/api/v1/planner/exams` | Create Exam | Bearer JWT |
| `DELETE` | `/api/v1/planner/exams/{exam_id}` | Delete Exam | Bearer JWT |
| `GET` | `/api/v1/planner/plan` | Get Weekly Plan | Bearer JWT |
| `POST` | `/api/v1/planner/plan/generate` | Generate Plan | Bearer JWT |
| `POST` | `/api/v1/planner/plan/recover-missed` | Recover Missed | Bearer JWT |
| `PATCH` | `/api/v1/planner/plan/{item_id}` | Update Plan Item | Bearer JWT |
| `GET` | `/api/v1/planner/subjects` | List Subjects | Bearer JWT |
| `POST` | `/api/v1/planner/subjects` | Create Subject | Bearer JWT |
| `DELETE` | `/api/v1/planner/subjects/{subject_id}` | Delete Subject | Bearer JWT |
| `GET` | `/api/v1/planner/summary` | Weekly Summary | Bearer JWT |
| `GET` | `/api/v1/planner/topics` | List Topics | Bearer JWT |
| `POST` | `/api/v1/planner/topics` | Create Topic | Bearer JWT |
| `PATCH` | `/api/v1/planner/topics/{topic_id}` | Update Topic | Bearer JWT |
| `POST` | `/api/v1/planner/topics/{topic_id}/spaced-revision` | Advance Spaced Revision | Bearer JWT |
| `GET` | `/api/v1/profile` | Get Profile | Bearer JWT |
| `PATCH` | `/api/v1/profile` | Update Profile | Bearer JWT |
| `GET` | `/api/v1/sync/blobs` | List Encrypted Blobs | Bearer JWT |
| `PUT` | `/api/v1/sync/blobs/{blob_key}` | Upsert Encrypted Blob | Bearer JWT |
| `DELETE` | `/api/v1/sync/blobs/{blob_key}` | Delete Encrypted Blob | Bearer JWT |
| `GET` | `/api/v1/wellbeing/helplines` | List Helplines | Public / Optional |
| `GET` | `/api/v1/wellbeing/journal` | List Journal Entries | Bearer JWT |
| `POST` | `/api/v1/wellbeing/journal` | Create Journal Entry | Bearer JWT |
| `DELETE` | `/api/v1/wellbeing/journal/{entry_id}` | Delete Journal Entry | Bearer JWT |
| `GET` | `/api/v1/wellbeing/mood-checkins` | List Mood Checkins | Bearer JWT |
| `POST` | `/api/v1/wellbeing/mood-checkins` | Create Mood Checkin | Bearer JWT |
| `POST` | `/api/v1/wellbeing/overwhelmed` | Overwhelmed Support | Bearer JWT |
| `GET` | `/health` | Health Check | Public / Optional |
