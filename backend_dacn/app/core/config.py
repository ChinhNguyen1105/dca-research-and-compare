from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Centralized application configuration."""

    APP_NAME: str = "IP-DCA System"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_PREFIX: str = "/api/ip-dca"

    DATABASE_URL: str = Field(min_length=1)

    STORAGE_ROOT: str = "./storage"
    MAX_UPLOAD_SIZE_MB: int = Field(default=100, ge=1)
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
        validate_default=True,
    )

    @field_validator("DATABASE_URL")
    @classmethod
    def validate_database_url(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("DATABASE_URL must not be empty.")

        return value

    @field_validator("API_PREFIX")
    @classmethod
    def normalize_api_prefix(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("API_PREFIX must not be empty.")

        if not value.startswith("/"):
            value = f"/{value}"

        return value.rstrip("/") or "/"

    @field_validator("APP_NAME", "APP_ENV")
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Configuration value must not be empty.")

        return value

    @field_validator("STORAGE_ROOT")
    @classmethod
    def normalize_storage_root(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("STORAGE_ROOT must not be empty.")

        path = Path(value)

        if not path.is_absolute():
            path = BASE_DIR / path

        return str(path.resolve())

    @property
    def storage_path(self) -> Path:
        """Return the absolute storage directory."""
        return Path(self.STORAGE_ROOT)

    @property
    def max_upload_size_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024
settings = Settings()
