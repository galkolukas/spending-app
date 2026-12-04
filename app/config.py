"""
Configuration management using Pydantic Settings.

This module handles all application configuration through environment variables.
Pydantic Settings automatically loads from .env file and validates types.
"""
from typing import List, Union
from pydantic_settings import BaseSettings
from pydantic import field_validator
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Database
    database_url: str = "postgresql+asyncpg://spending_user:spending_pass@localhost:5432/spending_db"

    # App
    app_name: str = "Expense Tracker"
    debug: bool = False
    secret_key: str  # Required, no default - must be set via env var
    cors_origins: Union[List[str], str] = ["http://localhost:8000"]
    logging_level: str = "INFO"

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        """Parse CORS origins from JSON array or comma-separated string."""
        if isinstance(v, str):
            # Try JSON first
            import json
            try:
                parsed = json.loads(v)
                if isinstance(parsed, list):
                    return parsed
            except json.JSONDecodeError:
                pass
            # Fall back to comma-separated
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    @field_validator("database_url", mode="before")
    @classmethod
    def ensure_asyncpg_dialect(cls, v: str) -> str:
        """Convert standard postgresql:// to postgresql+asyncpg:// for async SQLAlchemy."""
        if isinstance(v, str) and v.startswith("postgresql://") and not v.startswith("postgresql+asyncpg://"):
            return v.replace("postgresql://", "postgresql+asyncpg://", 1)
        return v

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