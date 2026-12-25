"""Environment-backed application settings.

All configuration comes from environment variables (or a local .env file).
Secrets are never hard-coded; see .env.example at the repository root.
"""

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # Root .env first, backend-local .env overrides; real env vars win over both.
        env_file=("../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # --- Application ---
    app_env: Literal["local", "test", "staging", "production"] = "local"
    app_version: str = "0.1.0"
    app_base_url: str = "http://localhost:8000"
    log_level: str = "INFO"

    # --- CORS ---
    cors_origins: str = "http://localhost:5173"

    # --- Database ---
    # Runtime connection used by the app. Points at the least-privilege
    # runtime role (parivaar_app) in deployed environments.
    database_url: str | None = None
    # Owner/admin role used ONLY by Alembic migrations. Never used at runtime.
    migration_database_url: str | None = None

    # --- Supabase Auth ---
    supabase_url: str | None = None
    supabase_anon_key: str | None = None
    # JWKS endpoint is derived from supabase_url; override only if needed.
    supabase_jwks_url: str | None = None

    # --- Sarvam AI (populated in later iterations; kept here for config cohesion) ---
    sarvam_api_subscription_key: str | None = None
    sarvam_llm_model: str = "sarvam-105b"
    sarvam_stt_model: str = "saaras:v4"
    sarvam_tts_model: str = "bulbul:v4-flash"

    # --- Limits / guardrails ---
    max_request_bytes: int = Field(default=8 * 1024 * 1024)  # 8 MiB (covers 5MB audio + overhead)
    max_text_chars: int = 8000
    max_audio_bytes: int = 5 * 1024 * 1024
    max_audio_seconds: int = 60
    ai_daily_call_budget: int = 200
    terms_version: str = "2026-12-25"

    # --- Hashing ---
    log_hash_secret: str | None = None

    @field_validator("cors_origins")
    @classmethod
    def _strip_origins(cls, v: str) -> str:
        return ",".join(o.strip() for o in v.split(",") if o.strip())

    @property
    def cors_origin_list(self) -> list[str]:
        return [o for o in self.cors_origins.split(",") if o]

    @property
    def effective_jwks_url(self) -> str | None:
        if self.supabase_jwks_url:
            return self.supabase_jwks_url
        if self.supabase_url:
            return f"{self.supabase_url.rstrip('/')}/auth/v1/.well-known/jwks.json"
        return None

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
