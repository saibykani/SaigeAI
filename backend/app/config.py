"""Application settings loaded from environment variables (never hard-coded)."""

from functools import lru_cache
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    # env_ignore_empty: a blank variable (common when pasting .env files into a hosting
    # dashboard) falls back to the default instead of failing validation.
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore",
                                      env_ignore_empty=True)

    environment: str = "development"

    mongodb_uri: str = Field(..., description="MongoDB Atlas connection string")
    mongodb_db: str = "saige_ai"

    jwt_secret: str = Field(..., min_length=32)
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 15
    refresh_token_days: int = 30  # sliding: every refresh issues a fresh 30-day cookie
    cookie_secure: bool = False

    google_client_id: str | None = None
    google_client_secret: str | None = None
    google_redirect_uri: str = "http://localhost:3000/api/auth/google/callback"

    openai_api_key: str | None = None
    # Optional Claude enrichment for job-description parsing. Everything works without it.
    anthropic_api_key: str | None = None
    llm_model: str = "claude-opus-5"
    gemini_api_key: str | None = None  # Google AI Studio / Gemini API key; when set, Gemini is the AI engine
    gemini_model: str = "gemini-2.5-flash"

    frontend_url: str = "http://localhost:3000"
    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:3000"]

    max_upload_mb: int = 5

    # Optional Adzuna job-search API (free key at developer.adzuna.com) for job discovery.
    adzuna_app_id: str | None = None
    adzuna_app_key: str | None = None
    # Optional Jooble job-search API (free key at jooble.org/api/about) for more listings, any role.
    jooble_api_key: str | None = None
    # Optional Telegram bot (create one with @BotFather) for free notification alerts.
    telegram_bot_token: str | None = None
    telegram_bot_username: str | None = None
    # Optional Web Push (phone notifications from the installed PWA). Generate keys: see docs/DEPLOYMENT.md.
    vapid_public_key: str | None = None
    vapid_private_key: str | None = None
    vapid_subject: str = "mailto:info.saigeai@gmail.com"
    # Optional WhatsApp Business Cloud API (Meta) for two-way chat with Saige.
    whatsapp_token: str | None = None
    whatsapp_phone_number_id: str | None = None
    whatsapp_verify_token: str | None = None
    whatsapp_app_secret: str | None = None
    adzuna_country: str = "in"

    # Shared secret for /api/cron/daily (Vercel Cron sends it as a Bearer token).
    cron_secret: str | None = None
    # Saige's own sender for emails Saige sends to the user (job digests). A separate Gmail with an App Password, e.g.
    # saige.noreply@gmail.com. When unset, digests fall back to the user's own connected Gmail.
    saige_mail_user: str | None = None
    saige_mail_app_password: str | None = None
    saige_mail_from_name: str = "Saige AI"
    # Preferred once Saige has its own domain: Resend (resend.com) with a verified domain, e.g. RESEND_FROM=noreply@saige-ai.in.
    resend_api_key: str | None = None
    resend_from: str | None = None

    # Optional LinkedIn app ("Share on LinkedIn") for the daily posting agent.
    linkedin_client_id: str | None = None
    linkedin_client_secret: str | None = None
    linkedin_api_version: str = "202509"

    # Comma-separated super admin emails (admin dashboard, can promote/demote admins). The owner is always included.
    super_admin_email: str | None = "saibykani07@gmail.com"

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_origins(cls, v: object) -> object:
        if isinstance(v, str):
            return [o.strip() for o in v.split(",") if o.strip()]
        return v

    @property
    def google_oauth_enabled(self) -> bool:
        return bool(self.google_client_id and self.google_client_secret)

    @property
    def gemini_enabled(self) -> bool:
        # Google API keys start with "AIza"; placeholders or stray env values don't enable Gemini.
        return bool(self.gemini_api_key and self.gemini_api_key.startswith("AIza"))

    @property
    def llm_enabled(self) -> bool:
        # Only a real Anthropic key enables Claude; placeholders or stray env values don't.
        return bool(self.anthropic_api_key and self.anthropic_api_key.startswith("sk-ant-"))

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
