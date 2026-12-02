from functools import lru_cache
from typing import List, Set

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
        protected_namespaces=("settings_",),
    )

    app_name: str = "PadiCare AI BFF"
    environment: str = "development"
    debug: bool = False
    log_level: str = "INFO"

    api_key: str = Field(..., min_length=1)
    cors_origins: str = "*"

    storage_base_url: str = ""

    model_path: str = "MobileNetV2_RiceLeaf.onnx"
    model_url: str | None = None
    preload_model: bool = True

    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.1-flash-lite-preview"

    db_host: str | None = None
    db_port: int = 5432
    db_user: str | None = None
    db_password: str | None = None
    db_name: str | None = None
    db_connect_timeout: int = 10

    minio_endpoint: str = "storage-minio:9000"
    minio_bucket: str = "rld-storage"
    minio_access_key: str | None = None
    minio_secret_key: str | None = None
    minio_region: str = "us-east-1"
    minio_secure: bool = False
    minio_timeout: int = 10

    max_upload_bytes: int = 5 * 1024 * 1024
    allowed_image_types: str = "image/jpeg,image/png,image/webp"

    rate_limit_enabled: bool = True
    rate_limit_requests: int = 60
    rate_limit_window_seconds: int = 60

    request_id_header: str = "X-Request-ID"

    @field_validator("log_level")
    @classmethod
    def normalize_log_level(cls, value: str) -> str:
        return value.upper()

    @field_validator(
        "max_upload_bytes",
        "rate_limit_requests",
        "rate_limit_window_seconds",
        "db_port",
        "minio_timeout",
    )
    @classmethod
    def must_be_positive(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("harus lebih besar dari 0")
        return value

    @property
    def cors_origin_list(self) -> List[str]:
        raw = self.cors_origins.strip()
        if not raw or raw == "*":
            return ["*"]
        return [origin.strip() for origin in raw.split(",") if origin.strip()]

    @property
    def allowed_image_types_set(self) -> Set[str]:
        return {
            item.strip().lower()
            for item in self.allowed_image_types.split(",")
            if item.strip()
        }

    @property
    def max_upload_mb(self) -> float:
        return round(self.max_upload_bytes / (1024 * 1024), 2)


@lru_cache
def get_settings() -> Settings:
    return Settings()
