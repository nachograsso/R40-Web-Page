"""Dependencias de sesión y rol, probadas con rutas de prueba."""

from collections.abc import Callable

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.deps import AdminUser, CurrentUser, DbSession, OptionalUser
from app.core.security import AUTH_COOKIE
from app.models import Category, User
from app.models.enums import UserRole
from tests.factories import make_user

Login = Callable[[User], TestClient]


@pytest.fixture(autouse=True)
def _test_routes(app: FastAPI) -> None:
    @app.get("/_test/me")
    def _me(user: CurrentUser) -> dict[str, int]:
        return {"id": user.id}

    @app.get("/_test/optional")
    def _optional(user: OptionalUser) -> dict[str, int | None]:
        return {"id": user.id if user else None}

    @app.get("/_test/admin")
    def _admin(user: AdminUser) -> dict[str, int]:
        return {"id": user.id}

    @app.post("/_test/categories")
    def _create(db: DbSession, user: AdminUser) -> dict[str, int | None]:
        category = Category(name="Nueva", slug="nueva")
        db.add(category)
        db.flush()
        return {"created_by": category.created_by}


def test_sin_cookie_responde_401(client: TestClient) -> None:
    response = client.get("/_test/me")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


def test_token_invalido_responde_401(client: TestClient) -> None:
    client.cookies.set(AUTH_COOKIE, "basura")
    assert client.get("/_test/me").status_code == 401


def test_usuario_logueado(db: Session, login_as: Login) -> None:
    user = make_user(db)
    response = login_as(user).get("/_test/me")

    assert response.status_code == 200
    assert response.json() == {"id": user.id}


def test_usuario_desactivado_responde_403(db: Session, login_as: Login) -> None:
    client = login_as(make_user(db, is_active=False))
    response = client.get("/_test/me")

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "user_inactive"


def test_cliente_en_ruta_admin_responde_403(db: Session, login_as: Login) -> None:
    assert login_as(make_user(db)).get("/_test/admin").status_code == 403


def test_admin_en_ruta_admin(db: Session, login_as: Login) -> None:
    assert login_as(make_user(db, role=UserRole.ADMIN)).get("/_test/admin").status_code == 200


def test_usuario_opcional(client: TestClient, db: Session, login_as: Login) -> None:
    assert client.get("/_test/optional").json() == {"id": None}

    user = make_user(db)
    assert login_as(user).get("/_test/optional").json() == {"id": user.id}


def test_la_auditoria_registra_al_usuario_logueado(db: Session, login_as: Login) -> None:
    admin = make_user(db, role=UserRole.ADMIN)
    response = login_as(admin).post("/_test/categories")

    assert response.json() == {"created_by": admin.id}
