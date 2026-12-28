"""App settings, read from environment variables and backend/.env (ADR-027)."""
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "CampusMate"
    database_url: str = "sqlite:///./campusmate.db"
    cors_origins: list[str] = ["http://localhost:4200"]

    # Firebase project whose ID tokens the API accepts (ADR-004). Not a secret: it is also in the front end.
    firebase_project_id: str = "campusmate-f6440"
    # Optional path to a Firebase service-account key file, kept outside Git. Verifying ID tokens
    # does not need it; only Admin SDK calls that change Firebase users do.
    firebase_credentials_path: str | None = None

    # Attendance students must keep, in percent (ADR-013).
    attendance_threshold_percent: int = Field(default=75, ge=1, le=99)

    # AI models, called through OpenRouter from the back end only (ADR-005). The key is a secret: it
    # belongs in .env. Without a key or a model the AI features answer "unavailable" (US-016).
    openrouter_api_key: str = ""
    ai_model: str = ""
    ai_fallback_models: str = ""  # comma-separated, tried in order (ADR-018)
    # AI requests each student may make per day, because the free quota is shared (ADR-024).
    ai_daily_limit: int = Field(default=20, ge=1)

    # Where original note files are kept, relative to backend/. Empty: don't keep them (ADR-014).
    upload_dir: str = "uploads"

    @property
    def ai_models(self) -> list[str]:
        """The main model first, then the fallbacks."""
        return [name.strip() for name in f"{self.ai_model},{self.ai_fallback_models}".split(",") if name.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
