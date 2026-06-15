"""
Application configuration loaded from environment variables.

Uses pydantic-settings for validated, typed configuration.
All secrets are loaded from .env or system environment variables.
"""

import logging
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    """Application settings with environment variable binding."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Supabase (required)
    supabase_url: str
    supabase_service_key: str

    # AWS Bedrock
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    aws_region: str = "us-east-1"
    bedrock_model_id: str = "anthropic.claude-3-sonnet-20240229-v1:0"

    # Google Gemini (free-tier AI)
    gemini_api_key: str = ""
    gemini_model: str = "gemini-flash-latest"

    # Weather (optional — system works without it)
    weather_api_key: str = ""

    # Application
    debug: bool = False
    log_level: str = "INFO"

    @property
    def is_weather_configured(self) -> bool:
        """Check if weather API is available."""
        return bool(self.weather_api_key)


@lru_cache()
def get_settings() -> Settings:
    """
    Return cached application settings.
    Uses lru_cache to avoid re-reading .env on every access.
    """
    try:
        s = Settings()  # type: ignore[call-arg]
        logger.info("Configuration loaded successfully")
        logger.info(f"Supabase URL: {s.supabase_url[:30]}...")
        logger.info(f"AWS Region: {s.aws_region}")
        logger.info(f"Weather API configured: {s.is_weather_configured}")
        return s
    except Exception as e:
        logger.error(f"Failed to load configuration: {e}")
        raise


# Module-level convenience accessor
settings = get_settings()
