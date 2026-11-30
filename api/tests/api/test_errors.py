from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

from app.core.config import Settings
from app.core.errors import ConflictError, NotFoundError
from app.main import create_app


class _Item(BaseModel):
    quantity: int = Field(gt=0)


def _app_with_test_routes() -> FastAPI:
    app = create_app(Settings(_env_file=None, environment="test"))

    @app.get("/_test/not-found")
    def _not_found() -> None:
        raise NotFoundError("Producto inexistente")

    @app.get("/_test/conflict")
    def _conflict() -> None:
        raise ConflictError("Stock insuficiente", details={"available": 2})

    @app.post("/_test/items")
    def _create(item: _Item) -> _Item:
        return item

    return app


client = TestClient(_app_with_test_routes())


def test_domain_error_404() -> None:
    response = client.get("/_test/not-found")
    assert response.status_code == 404
    assert response.json() == {
        "error": {"code": "not_found", "message": "Producto inexistente", "details": None}
    }


def test_domain_error_con_detalles() -> None:
    response = client.get("/_test/conflict")
    assert response.status_code == 409
    assert response.json()["error"] == {
        "code": "conflict",
        "message": "Stock insuficiente",
        "details": {"available": 2},
    }


def test_error_de_validacion_formato_uniforme() -> None:
    response = client.post("/_test/items", json={"quantity": 0})
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert error["details"][0]["field"] == "quantity"


def test_ruta_inexistente_formato_uniforme() -> None:
    response = client.get("/no-existe")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "http_error"


def test_docs_deshabilitado_en_produccion() -> None:
    prod = TestClient(
        create_app(Settings(_env_file=None, environment="production", jwt_secret="s" * 32))
    )
    assert prod.get("/docs").status_code == 404
