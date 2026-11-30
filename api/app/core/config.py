"""Configuración de la API leída desde variables de entorno (o un archivo .env)."""

from functools import lru_cache
from typing import Annotated, Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

Environment = Literal["local", "test", "staging", "production"]

_PSYCOPG_PREFIX = "postgresql+psycopg://"


def normalize_database_url(url: str) -> str:
    """Convierte la URL de Railway (postgres:// o postgresql://) al driver psycopg 3."""
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return _PSYCOPG_PREFIX + url.removeprefix(prefix)
    return url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    environment: Environment = "local"
    database_url: str = "postgresql+psycopg://r40:r40@localhost:5432/r40"
    # Base que usan los tests de API (se recrea con alembic upgrade head).
    test_database_url: str = "postgresql+psycopg://r40:r40@localhost:5432/r40_test"
    frontend_url: str = "http://localhost:5173"
    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:5173"]

    # Administrador inicial que crea el seed (si no están, no se crea).
    seed_admin_email: str | None = None
    seed_admin_password: str | None = None

    @field_validator("database_url", "test_database_url")
    @classmethod
    def _normalize_database_url(cls, value: str) -> str:
        return normalize_database_url(value)

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_cors_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @property
    def docs_enabled(self) -> bool:
        """Swagger (/docs) disponible en todos los entornos salvo producción."""
        return self.environment != "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
