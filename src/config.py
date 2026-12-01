"""Application settings loaded from environment variables / .env."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = "postgresql://poporadar:poporadar_dev@localhost:5432/poporadar"
    allowed_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    http_user_agent: str = "PopoRadar/0.1 (https://github.com/poporadar)"
    http_timeout_seconds: float = 30.0
    population_years: list[int] = [2023, 2024, 2025]
    clinical_years: list[int] = [2024, 2025, 2026]
    weather_lookback_days: int = 21


settings = Settings()
