"""Configuración de la API leída desde variables de entorno (o un archivo .env)."""

from functools import lru_cache
from typing import Annotated, Literal

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

Environment = Literal["local", "test", "staging", "production"]

_PSYCOPG_PREFIX = "postgresql+psycopg://"

# Solo para local y tests: en staging/producción JWT_SECRET es obligatorio.
DEV_JWT_SECRET = "dev-secret-no-usar-en-produccion"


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

    # Sesión: JWT firmado (HS256) guardado en una cookie httpOnly.
    jwt_secret: str = DEV_JWT_SECRET
    jwt_expire_minutes: int = 1440
    password_reset_minutes: int = 60

    # Emails transaccionales (Resend). Sin API key se loguean en la consola.
    resend_api_key: str | None = None
    email_from: str = "R40 <no-reply@r40.com.ar>"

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

    @model_validator(mode="after")
    def _require_strong_jwt_secret(self) -> "Settings":
        if self.is_deployed and (self.jwt_secret == DEV_JWT_SECRET or len(self.jwt_secret) < 32):
            raise ValueError("JWT_SECRET debe definirse con al menos 32 caracteres")
        return self

    @property
    def is_deployed(self) -> bool:
        """Staging o producción (detrás de HTTPS)."""
        return self.environment in ("staging", "production")

    @property
    def cookie_secure(self) -> bool:
        return self.is_deployed

    @property
    def docs_enabled(self) -> bool:
        """Swagger (/docs) disponible en todos los entornos salvo producción."""
        return self.environment != "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
