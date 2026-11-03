"""
BankShield Application Configuration.

Loads settings from environment variables with sensible defaults.
"""

import os
from pathlib import Path
from functools import lru_cache

from pydantic_settings import BaseSettings
from pydantic import Field


# Project root is two levels up from this file (backend/app/config.py -> BankShield/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Database
    database_url: str = Field(
        default=f"sqlite:///{PROJECT_ROOT / 'bankshield.db'}",
        alias="DATABASE_URL",
    )
    use_sqlite: bool = Field(default=True, alias="USE_SQLITE")
    database_url_sqlite: str = Field(
        default=f"sqlite:///{PROJECT_ROOT / 'bankshield.db'}",
        alias="DATABASE_URL_SQLITE",
    )

    # API
    api_host: str = Field(default="0.0.0.0", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")
    api_reload: bool = Field(default=True, alias="API_RELOAD")
    api_cors_origins: list[str] = Field(
        default=["http://localhost:8501", "http://localhost:3000"],
        alias="API_CORS_ORIGINS",
    )

    # ML Model
    model_path: str = Field(
        default=str(PROJECT_ROOT / "ml" / "artifacts" / "best_model.joblib"),
        alias="MODEL_PATH",
    )
    pipeline_path: str = Field(
        default=str(PROJECT_ROOT / "ml" / "artifacts" / "preprocessing_pipeline.joblib"),
        alias="PIPELINE_PATH",
    )
    model_version: str = Field(default="1.0", alias="MODEL_VERSION")

    # Data
    raw_data_path: str = Field(
        default=str(PROJECT_ROOT / "data" / "raw" / "paysim.csv"),
        alias="RAW_DATA_PATH",
    )
    processed_data_path: str = Field(
        default=str(PROJECT_ROOT / "data" / "processed" / "transactions_clean.csv"),
        alias="PROCESSED_DATA_PATH",
    )

    # Logging
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    # Dashboard
    dashboard_port: int = Field(default=8501, alias="DASHBOARD_PORT")
    api_base_url: str = Field(default="http://localhost:8000", alias="API_BASE_URL")

    model_config = {
        "env_file": str(PROJECT_ROOT / ".env"),
        "env_file_encoding": "utf-8",
        "extra": "ignore",
        "populate_by_name": True,
    }

    @property
    def effective_database_url(self) -> str:
        """Return the database URL to use based on configuration."""
        if self.use_sqlite:
            return self.database_url_sqlite
        return self.database_url


@lru_cache()
def get_settings() -> Settings:
    """Get cached application settings."""
    return Settings()
