"""Environment-backed application configuration. All secrets come from .env."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    """Typed settings loaded from .env or environment variables."""

    app_name: str = "Urdu Voice Booking Agent API"
    app_version: str = "0.1.0"
    environment: str = "development"

    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db_name: str = "urdu_voice_booking"

    # Never hardcode production secrets; empty default causes clear 503 if unconfigured.
    jwt_secret: str = ""
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 30
    frontend_origin: str = "http://localhost:3000"
    service_token: str = ""

    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    elevenlabs_api_key: str = ""
    elevenlabs_voice_id: str = ""
    elevenlabs_tts_model: str = "elevenlabs_multilingual_v2"
    elevenlabs_stt_model: str = "scribe_v1"
    elevenlabs_stt_language: str = "urd"
    elevenlabs_output_format: str = "mp3_44100_128"

    model_config = SettingsConfigDict(
        env_file=(str(ROOT_DIR / ".env"), str(BACKEND_DIR / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def has_gemini(self) -> bool:
        key = self.gemini_api_key.strip()
        return bool(key) and not key.startswith("your-")

    @property
    def has_elevenlabs(self) -> bool:
        key = self.elevenlabs_api_key.strip()
        voice = self.elevenlabs_voice_id.strip()
        return (
            bool(key)
            and not key.startswith("your-")
            and bool(voice)
            and not voice.startswith("your-")
        )

    @property
    def has_elevenlabs_key_only(self) -> bool:
        key = self.elevenlabs_api_key.strip()
        return bool(key) and not key.startswith("your-")


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance; call get_settings.cache_clear() to reload."""
    return Settings()
