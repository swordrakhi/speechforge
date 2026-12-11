"""Runtime configuration (environment variables / .env)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import quote

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]
DEV_JWT_SECRET = "dev-secret-change-me"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(REPO_ROOT / ".env", ".env"), extra="ignore")

    environment: Literal["dev", "test", "prod"] = "dev"
    log_level: str = "INFO"

    # --- database: either a full URL, or parts (ECS injects the RDS secret as DB_USER/DB_PASSWORD)
    database_url: str = "postgresql+asyncpg://speechforge:speechforge@localhost:5432/speechforge"
    db_host: str | None = None
    db_port: int = 5432
    db_name: str = "speechforge"
    db_user: str | None = None
    db_password: SecretStr | None = None
    db_ssl: bool = False  # RDS for PostgreSQL 15+ enforces TLS (rds.force_ssl=1)
    auto_create_tables: bool = False  # tests/dev convenience; production uses Alembic

    # --- auth
    jwt_secret: SecretStr = SecretStr(DEV_JWT_SECRET)
    jwt_expire_minutes: int = 60 * 24
    cors_origins: str = "http://localhost:5173,http://localhost:8080"

    # --- model
    model_dir: Path = REPO_ROOT / "ml" / "artifacts"
    scorer_threads: int = 2

    # --- transcription
    transcriber: Literal["wispr", "openai", "mock"] = "mock"
    transcriber_fallback: Literal["openai", "none"] = "openai"
    wispr_api_key: SecretStr | None = None
    wispr_base_url: str = "https://platform-api.wisprflow.ai/api/v1/dash"
    commit_timeout_s: float = 8.0
    max_session_seconds: int = 600

    # --- OpenAI
    openai_api_key: SecretStr | None = None
    openai_base_url: str = "https://api.openai.com/v1"
    openai_realtime_url: str = "wss://api.openai.com/v1/realtime?intent=transcription"
    openai_debate_model: str = "gpt-6.2-sol"
    openai_judge_model: str = "gpt-6.2-sol"
    openai_transcribe_model: str = "gpt-live-transcribe"
    openai_file_transcribe_model: str = "gpt-transcribe"

    @model_validator(mode="after")
    def _compose_database_url(self) -> Settings:
        if self.db_host and self.db_user and self.db_password:
            pwd = quote(self.db_password.get_secret_value(), safe="")
            self.database_url = (
                f"postgresql+asyncpg://{quote(self.db_user, safe='')}:{pwd}@{self.db_host}:{self.db_port}/{self.db_name}"
            )
            if self.db_ssl:
                self.database_url += "?ssl=require"
        return self

    @model_validator(mode="after")
    def _require_real_secret_in_prod(self) -> Settings:
        secret = self.jwt_secret.get_secret_value()
        if self.environment == "prod" and (secret == DEV_JWT_SECRET or len(secret) < 32):
            raise ValueError("JWT_SECRET must be set to a random string of at least 32 characters in production")
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def wispr_ws_url(self) -> str:
        return self.wispr_base_url.replace("https://", "wss://").replace("http://", "ws://").rstrip("/") + "/ws"

    @property
    def openai_enabled(self) -> bool:
        return bool(self.openai_api_key and self.openai_api_key.get_secret_value())

    @property
    def wispr_enabled(self) -> bool:
        return bool(self.wispr_api_key and self.wispr_api_key.get_secret_value())


@lru_cache
def get_settings() -> Settings:
    return Settings()
