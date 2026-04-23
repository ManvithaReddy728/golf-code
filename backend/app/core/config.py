from __future__ import annotations

from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="APP_", extra="ignore")

    env: str = "dev"
    secret_key: str = "change-me"
    jwt_alg: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 7

    database_url: str = "sqlite:///./app.db"

    cors_origins: str = "http://localhost:5173"

    docker_enabled: bool = True
    docker_timeout_seconds: int = 2
    docker_memory: str = "256m"
    docker_cpus: float = 1.0

    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()


class PublicConfig(BaseModel):
    env: str
    docker_enabled: bool

