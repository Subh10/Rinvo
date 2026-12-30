"""Environment-backed settings for Rinvo."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="RINVO_",
        env_file=".env",
        extra="ignore",
    )

    backend: str = "kokoro"
    model_id: str = "kokoro-82m"
    device: str = "auto"
    precision: str = "fp32"
    cache_dir: Path = Path.home() / ".cache" / "rinvo"
    default_voice: str | None = None

    max_text_chars: int = Field(default=5000, ge=1, le=100000)
    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=1, le=65535)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()