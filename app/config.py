"""Environment-based configuration. Values come from real env vars or a local `.env` file."""
from functools import lru_cache
from pathlib import Path

from pydantic import Field, ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.domain import AuthMode

ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", env_file_encoding="utf-8", extra="ignore")

    # Required on purpose: there is no silent fallback database.
    database_url: str = Field(..., description="SQLAlchemy URL, e.g. postgresql+psycopg://user:pw@localhost:5432/contextos")
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    max_upload_mb: int = Field(100, ge=1, le=2048)
    sql_echo: bool = False
    # 'local': requests without credentials run as the built-in local user (single-user development).
    # 'token': every request needs a valid API token. Use this for anything reachable from a network.
    auth_mode: AuthMode = "local"

    @field_validator("database_url")
    @classmethod
    def _use_psycopg3(cls, v: str) -> str:
        """A bare postgresql:// URL would select psycopg2; force the psycopg 3 driver."""
        v = v.strip()
        for prefix in ("postgresql://", "postgres://"):
            if v.startswith(prefix):
                return "postgresql+psycopg://" + v[len(prefix):]
        return v

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    try:
        return Settings()  # type: ignore[call-arg]  # database_url comes from the environment
    except ValidationError as e:
        raise RuntimeError(
            "ContextOS configuration error: DATABASE_URL is missing or invalid. Copy .env.example to "
            f".env in the project root ({ROOT}) and set DATABASE_URL, or set it as an environment variable.\n{e}"
        ) from e
