"""Read and validate process settings when an entry point starts."""

import os
from enum import StrEnum

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError


class Environment(StrEnum):
    DEVELOPMENT = "development"
    TEST = "test"
    PRODUCTION = "production"


class LogLevel(StrEnum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="SKILLPULSE_", frozen=True, hide_input_in_errors=True
    )
    environment: Environment
    log_level: LogLevel
    database_url: SecretStr = SecretStr("sqlite:///skillpulse.sqlite")

    @field_validator("database_url")
    @classmethod
    def validate_url(cls, value: SecretStr) -> SecretStr:
        try:
            url = make_url(value.get_secret_value())
        except (ArgumentError, ValueError):
            raise ValueError("Invalid database URL") from None
        if url.drivername not in {"postgresql+psycopg", "sqlite"} or not url.database:
            raise ValueError("Expected a postgresql+psycopg or sqlite database")
        return value


def load_settings() -> Settings:
    """Read current values without caching settings or exposing invalid input."""
    try:
        environment = Environment(
            os.getenv("SKILLPULSE_ENV", "development").strip().lower()
        )
    except ValueError:
        raise ValueError(
            "SKILLPULSE_ENV must be development, test or production"
        ) from None

    try:
        level = LogLevel(os.getenv("SKILLPULSE_LOG_LEVEL", "INFO").strip().upper())
    except ValueError:
        raise ValueError(
            "SKILLPULSE_LOG_LEVEL must be DEBUG, INFO, WARNING, ERROR or CRITICAL"
        ) from None

    return Settings(environment=environment, log_level=level)
