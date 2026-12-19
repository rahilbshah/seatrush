from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All backend configuration, read from environment variables (global.md)."""

    model_config = SettingsConfigDict(extra="ignore")

    app_name: str = "SeatRush API"
    database_url: str
    redis_url: str
    session_ttl_seconds: int = 86400
    environment: Literal["local", "test", "production"] = "local"
    host: str = "127.0.0.1"  # local only; Docker passes --host 0.0.0.0
    port: int = 8000


@lru_cache
def get_settings() -> Settings:
    return Settings()
