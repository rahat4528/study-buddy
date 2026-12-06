from __future__ import annotations

import base64
import hashlib
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Study Buddy API"
    app_version: str = "1.0.0"
    environment: str = "development"
    database_url: str = "sqlite:///./study_buddy.db"

    # Security & JWT
    jwt_secret_key: str = "dev-insecure-change-me-in-production-study-buddy-2026"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 14

    # Journal encryption at rest (32-byte urlsafe base64 Fernet key; derived deterministically in dev if unset)
    journal_encryption_key: str = ""

    # CORS & Rate Limiting
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000,http://localhost:8080"
    rate_limit_requests_per_minute: int = 120

    # Default staff bootstrap (dev/local only; override via env in prod)
    default_admin_email: str = "admin@studybuddy.app"
    default_admin_password: str = "AdminPass123!"
    default_editor_email: str = "editor@studybuddy.app"
    default_editor_password: str = "EditorPass123!"
    default_reviewer_email: str = "reviewer@studybuddy.app"
    default_reviewer_password: str = "ReviewerPass123!"
    default_scholar_email: str = "scholar@studybuddy.app"
    default_scholar_password: str = "ScholarPass123!"
    default_wellbeing_email: str = "wellbeing@studybuddy.app"
    default_wellbeing_password: str = "WellbeingPass123!"

    def resolved_fernet_key(self) -> bytes:
        if self.journal_encryption_key:
            return self.journal_encryption_key.encode("utf-8")
        digest = hashlib.sha256(f"study-buddy-journal:{self.jwt_secret_key}".encode("utf-8")).digest()
        return base64.urlsafe_b64encode(digest)

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
