from collections.abc import Iterator
from unittest.mock import MagicMock

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.core.db import get_db
from app.main import create_app


def _client_with_db(db: MagicMock) -> TestClient:
    app = create_app()

    def _override() -> Iterator[MagicMock]:
        yield db

    app.dependency_overrides[get_db] = _override
    return TestClient(app)


def test_health_ok() -> None:
    db = MagicMock()
    response = _client_with_db(db).get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "db": "ok"}
    db.execute.assert_called_once()


def test_health_base_caida_devuelve_503() -> None:
    db = MagicMock()
    db.execute.side_effect = OperationalError("SELECT 1", {}, Exception("sin conexión"))
    response = _client_with_db(db).get("/health")

    assert response.status_code == 503
    assert response.json() == {"status": "degraded", "db": "error"}
