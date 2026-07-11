from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "Tomorrow API"
    environment: str = "development"
    database_url: str = "sqlite:///./tomorrow.db"
    jwt_secret: str = "tomorrow-local-only-change-me"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = Field(default=15, ge=1, le=60)
    refresh_token_days: int = Field(default=14, ge=1, le=90)
    cors_origins: str = (
        "http://localhost:8081,http://127.0.0.1:8081,"
        "http://localhost:8082,http://127.0.0.1:8082,http://localhost:19006,http://localhost:3000"
    )
    cookie_secure: bool = False
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    auto_seed: bool = True
    auth_rate_limit: int = Field(default=5, ge=1, le=100)
    auth_rate_window_seconds: int = Field(default=60, ge=1, le=3600)
    ai_provider_order: str = "ollama,google,fallback"
    ai_timeout_seconds: float = Field(default=5.0, ge=0.5, le=30.0)
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "gemma4:12b"
    ollama_embed_model: str = "embeddinggemma"
    google_gemma_api_key: str | None = None
    gemini_api_key: str | None = None
    google_gemma_model: str = "gemma-4-26b-a4b-it"

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_database_url(cls, value: object) -> object:
        if isinstance(value, str):
            if value.startswith("postgres://"):
                return "postgresql+psycopg://" + value.removeprefix("postgres://")
            if value.startswith("postgresql://"):
                return "postgresql+psycopg://" + value.removeprefix("postgresql://")
        return value

    @model_validator(mode="after")
    def validate_cookie_policy(self) -> Settings:
        if self.cookie_samesite == "none" and not self.cookie_secure:
            raise ValueError("COOKIE_SECURE must be true when COOKIE_SAMESITE is none")
        providers = [value.strip().lower() for value in self.ai_provider_order.split(",")]
        if not providers or any(
            value not in {"ollama", "google", "fallback"} for value in providers
        ):
            raise ValueError(
                "AI_PROVIDER_ORDER may contain only ollama, google, and fallback"
            )
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def effective_google_gemma_api_key(self) -> str | None:
        return self.google_gemma_api_key or self.gemini_api_key


@lru_cache
def get_settings() -> Settings:
    return Settings()
