import pytest

from app.core.config import Settings, normalize_database_url


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("postgres://u:p@host:5432/db", "postgresql+psycopg://u:p@host:5432/db"),
        ("postgresql://u:p@host:5432/db", "postgresql+psycopg://u:p@host:5432/db"),
        ("postgresql+psycopg://u:p@host:5432/db", "postgresql+psycopg://u:p@host:5432/db"),
        ("sqlite:///local.db", "sqlite:///local.db"),
    ],
)
def test_normalize_database_url(url: str, expected: str) -> None:
    assert normalize_database_url(url) == expected


def test_settings_normaliza_database_url_de_railway() -> None:
    settings = Settings(_env_file=None, database_url="postgres://u:p@railway:5432/railway")
    assert settings.database_url == "postgresql+psycopg://u:p@railway:5432/railway"


def test_cors_origins_desde_variable_de_entorno(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORS_ORIGINS", "https://r40.com.ar, https://www.r40.com.ar,")
    settings = Settings(_env_file=None)
    assert settings.cors_origins == ["https://r40.com.ar", "https://www.r40.com.ar"]


@pytest.mark.parametrize(
    ("environment", "enabled"),
    [("local", True), ("test", True), ("staging", True), ("production", False)],
)
def test_docs_solo_fuera_de_produccion(environment: str, enabled: bool) -> None:
    settings = Settings(_env_file=None, environment=environment, jwt_secret="s" * 32)
    assert settings.docs_enabled is enabled


def test_settings_normaliza_test_database_url() -> None:
    settings = Settings(_env_file=None, test_database_url="postgres://u:p@localhost:5432/r40_test")
    assert settings.test_database_url == "postgresql+psycopg://u:p@localhost:5432/r40_test"
