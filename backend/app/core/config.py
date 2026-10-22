from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All backend configuration, read from environment variables (global.md)."""

    model_config = SettingsConfigDict(extra="ignore")

    app_name: str = "SeatRush API"
    environment: Literal["local", "test", "production"] = "local"


@lru_cache
def get_settings() -> Settings:
    return Settings()
