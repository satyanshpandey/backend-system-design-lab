from functools import lru_cache

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "ShopSphere"
    app_env: str = "development"
    database_url: str = "sqlite+pysqlite:///./shopsphere.db"
    jwt_secret_key: SecretStr = SecretStr(
        "local-development-secret-replace-before-deploy-000000000000"
    )
    access_token_minutes: int = Field(default=15, gt=0, le=60)
    refresh_token_days: int = Field(default=14, gt=0, le=90)
    redis_url: str = "redis://localhost:6379/0"

    @field_validator("jwt_secret_key")
    @classmethod
    def require_long_jwt_secret(cls, value: SecretStr) -> SecretStr:
        if len(value.get_secret_value()) < 32:
            raise ValueError("JWT_SECRET_KEY must contain at least 32 characters")
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
