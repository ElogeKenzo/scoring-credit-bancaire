"""Configuration lue dans les variables d'environnement (préfixe ``SCORING_``)."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SCORING_", extra="ignore")

    environment: Literal["development", "test", "recette", "production"] = "production"
    database_url: str = "sqlite:///./scoring.db"
    # Aucun défaut : l'application refuse de démarrer sans secret.
    secret_key: SecretStr = Field(min_length=32)
    frontend_origin: str = "http://localhost:3000"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    access_token_minutes: int = 15
    refresh_token_days: int = 7
    max_login_failures: int = 5
    lock_minutes: int = 15
    login_rate_per_minute: int = 10

    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_user: str | None = None
    smtp_password: SecretStr | None = None
    smtp_sender: str = "ne-pas-repondre@example.com"
    smtp_starttls: bool = True


@lru_cache
def get_settings() -> Settings:
    return Settings()
