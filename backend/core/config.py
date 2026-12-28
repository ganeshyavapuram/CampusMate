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


@lru_cache
def get_settings() -> Settings:
    return Settings()
