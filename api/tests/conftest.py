"""Fixtures compartidas.

Los tests unitarios no tocan la base. Los que piden `db` o `client` usan el
Postgres de test (TEST_DATABASE_URL): se migra una vez por sesión con
`alembic upgrade head` y cada test corre dentro de una transacción que se
revierte al terminar, así quedan aislados aunque hagan commit.
"""

from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.core.security import AUTH_COOKIE, create_access_token
from app.integrations.email import FakeEmailSender, get_email_sender
from app.main import create_app
from app.models import User

API_DIR = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def alembic_config() -> Config:
    """Configuración de Alembic apuntando a la base de test."""
    config = Config(str(API_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(API_DIR / "alembic"))
    config.set_main_option("sqlalchemy.url", get_settings().test_database_url.replace("%", "%%"))
    return config


@pytest.fixture(scope="session")
def engine(alembic_config: Config) -> Iterator[Engine]:
    url = get_settings().test_database_url
    engine = create_engine(url, pool_pre_ping=True, connect_args={"connect_timeout": 5})
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except OperationalError as exc:
        safe_url = engine.url.render_as_string(hide_password=True)
        pytest.fail(
            f"No hay conexión con la base de test ({safe_url}). "
            f"Levantala con `docker compose up -d db`.\n{exc}",
            pytrace=False,
        )
    command.upgrade(alembic_config, "head")
    yield engine
    engine.dispose()


@pytest.fixture
def db(engine: Engine) -> Iterator[Session]:
    with engine.connect() as connection:
        transaction = connection.begin()
        # Los commit() del código bajo prueba solo liberan un SAVEPOINT.
        session = Session(
            bind=connection,
            join_transaction_mode="create_savepoint",
            autoflush=False,
            expire_on_commit=False,
        )
        try:
            yield session
        finally:
            session.close()
            transaction.rollback()


@pytest.fixture
def test_settings() -> Settings:
    return Settings(_env_file=None, environment="test")


@pytest.fixture
def outbox() -> FakeEmailSender:
    """Emails "enviados" durante el test."""
    return FakeEmailSender()


@pytest.fixture
def app(db: Session, test_settings: Settings, outbox: FakeEmailSender) -> FastAPI:
    """App con get_db apuntando a la sesión del test (se le pueden sumar rutas de prueba)."""
    app = create_app(test_settings)
    app.dependency_overrides[get_email_sender] = lambda: outbox

    def _override_get_db() -> Iterator[Session]:
        yield db

    app.dependency_overrides[get_db] = _override_get_db
    return app


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def login_as(client: TestClient, test_settings: Settings) -> Callable[[User], TestClient]:
    """Deja al `client` con la sesión iniciada como el usuario dado."""

    def _login(user: User) -> TestClient:
        client.cookies.set(AUTH_COOKIE, create_access_token(user.id, test_settings))
        return client

    return _login
