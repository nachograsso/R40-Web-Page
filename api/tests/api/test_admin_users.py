"""Gestión de usuarios por el administrador."""

from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import User
from app.models.enums import UserRole
from tests.factories import make_user

Login = Callable[[User], TestClient]
NEW_ADMIN = {
    "email": "Encargado@R40.com.ar",
    "password": "clave-segura-123",
    "first_name": "Encargado",
    "last_name": "Tienda",
    "role": "admin",
}


@pytest.fixture
def admin(db: Session) -> User:
    return make_user(db, role=UserRole.ADMIN, first_name="Dueño")


@pytest.fixture
def client_admin(login_as: Login, admin: User) -> TestClient:
    return login_as(admin)


def test_admin_crea_otro_admin_que_puede_entrar_al_panel(client_admin: TestClient) -> None:
    response = client_admin.post("/admin/users", json=NEW_ADMIN)

    assert response.status_code == 201
    assert response.json()["role"] == "admin"
    assert response.json()["email"] == "encargado@r40.com.ar"

    client_admin.cookies.clear()
    login = client_admin.post(
        "/admin/auth/login",
        json={"email": "encargado@r40.com.ar", "password": "clave-segura-123"},
    )
    assert login.status_code == 200


def test_cliente_no_puede_crear_admins(db: Session, login_as: Login) -> None:
    client = login_as(make_user(db))
    assert client.post("/admin/users", json=NEW_ADMIN).status_code == 403


def test_sin_sesion_no_se_accede(client: TestClient) -> None:
    assert client.get("/admin/users").status_code == 401


def test_email_duplicado(client_admin: TestClient, admin: User) -> None:
    response = client_admin.post("/admin/users", json=NEW_ADMIN | {"email": admin.email})
    assert response.status_code == 409


def test_listado_paginado_y_filtrado(client_admin: TestClient, db: Session) -> None:
    for n in range(3):
        make_user(db, first_name=f"Cliente {n}")

    page = client_admin.get("/admin/users", params={"page": 1, "size": 2}).json()
    assert (page["total"], page["pages"], len(page["items"])) == (4, 2, 2)

    admins = client_admin.get("/admin/users", params={"role": "admin"}).json()
    assert [u["first_name"] for u in admins["items"]] == ["Dueño"]

    found = client_admin.get("/admin/users", params={"q": "cliente 1"}).json()
    assert [u["first_name"] for u in found["items"]] == ["Cliente 1"]

    # Los comodines de LIKE que escribe el usuario se toman literales.
    assert client_admin.get("/admin/users", params={"q": "%"}).json()["total"] == 0


@pytest.mark.parametrize("params", [{"size": 101}, {"page": 0}, {"role": "otro"}])
def test_parametros_de_listado_invalidos(client_admin: TestClient, params: dict) -> None:
    assert client_admin.get("/admin/users", params=params).status_code == 422


def test_desactivar_un_usuario_le_impide_entrar(
    client_admin: TestClient, db: Session, login_as: Login
) -> None:
    user = make_user(db)

    response = client_admin.patch(f"/admin/users/{user.id}", json={"is_active": False})

    assert response.status_code == 200
    assert response.json()["is_active"] is False
    assert login_as(user).get("/auth/me").status_code == 403


def test_un_admin_no_puede_desactivarse_a_si_mismo(client_admin: TestClient, admin: User) -> None:
    response = client_admin.patch(f"/admin/users/{admin.id}", json={"is_active": False})

    assert response.status_code == 409
    assert admin.is_active is True


def test_usuario_inexistente(client_admin: TestClient) -> None:
    assert client_admin.patch("/admin/users/999999", json={"is_active": True}).status_code == 404
