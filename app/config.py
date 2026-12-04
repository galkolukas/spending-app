"""
Configuration management using Pydantic Settings.

This module handles all application configuration through environment variables.
Pydantic Settings automatically loads from .env file and validates types.
"""
from typing import List
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Database
    database_url: str = "postgresql+asyncpg://spending_user:spending_pass@localhost:5432/spending_db"

    # App
    app_name: str = "Expense Tracker"
    debug: bool = False
    secret_key: str  # Required, no default - must be set via env var
    cors_origins: List[str] = ["http://localhost:8000"]
    logging_level: str = "INFO"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """
    Cached settings instance.

    Using @lru_cache ensures we only create one Settings instance
    and reuse it across the application (singleton pattern).
    """
    return Settings()