"""Registro, login, logout y sesión actual."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import AUTH_COOKIE, hash_password
from app.models import User
from app.models.enums import UserRole
from tests.factories import make_user

PASSWORD = "clave-segura-123"
REGISTER = {
    "email": "Cliente@Test.com",
    "password": PASSWORD,
    "first_name": "Ana",
    "last_name": "Pérez",
    "dni_cuit": "30.111.222",
}


def _user(db: Session, email: str = "ana@test.com", **kwargs: object) -> User:
    return make_user(db, email=email, password_hash=hash_password(PASSWORD), **kwargs)


def _login(client: TestClient, email: str, password: str = PASSWORD, admin: bool = False):
    url = "/admin/auth/login" if admin else "/auth/login"
    return client.post(url, json={"email": email, "password": password})


def test_registro_crea_cliente_y_deja_la_sesion_iniciada(client: TestClient, db: Session) -> None:
    response = client.post("/auth/register", json=REGISTER)

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "cliente@test.com"
    assert body["dni_cuit"] == "30111222"
    assert body["role"] == "cliente"
    assert AUTH_COOKIE in response.cookies
    assert client.get("/auth/me").json()["id"] == body["id"]

    user = db.get(User, body["id"])
    assert user.password_hash != PASSWORD


def test_registro_ignora_role_admin(client: TestClient, db: Session) -> None:
    response = client.post("/auth/register", json=REGISTER | {"role": "admin"})

    assert response.json()["role"] == "cliente"
    assert db.get(User, response.json()["id"]).role is UserRole.CLIENTE


def test_registro_con_email_duplicado(client: TestClient, db: Session) -> None:
    _user(db, email="cliente@test.com")
    response = client.post("/auth/register", json=REGISTER)

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "email_taken"


@pytest.mark.parametrize(
    ("field", "value"),
    [("email", "no-es-email"), ("password", "corta"), ("first_name", " "), ("dni_cuit", "123")],
)
def test_registro_con_datos_invalidos(client: TestClient, field: str, value: str) -> None:
    response = client.post("/auth/register", json=REGISTER | {field: value})

    assert response.status_code == 422
    assert response.json()["error"]["details"][0]["field"] == field


def test_login_ok_setea_cookie_httponly(client: TestClient, db: Session) -> None:
    _user(db)
    response = _login(client, "ANA@test.com")

    assert response.status_code == 200
    cookie = response.headers["set-cookie"]
    assert cookie.startswith(f"{AUTH_COOKIE}=")
    assert "HttpOnly" in cookie
    assert "samesite=lax" in cookie.lower()


@pytest.mark.parametrize("email", ["ana@test.com", "no-existe@test.com"])
def test_login_incorrecto_mismo_mensaje(client: TestClient, db: Session, email: str) -> None:
    _user(db)
    response = _login(client, email, "otra-clave")

    assert response.status_code == 401
    assert response.json()["error"]["message"] == "Email o contraseña incorrectos"
    assert "set-cookie" not in response.headers


def test_login_de_usuario_desactivado(client: TestClient, db: Session) -> None:
    _user(db, is_active=False)
    response = _login(client, "ana@test.com")

    assert response.status_code == 403
    assert response.json()["error"]["message"] == "Usuario desactivado"


def test_sexto_intento_fallido_responde_429(client: TestClient, db: Session) -> None:
    _user(db)
    for _ in range(5):
        assert _login(client, "ana@test.com", "otra-clave").status_code == 401

    response = _login(client, "ana@test.com")  # aunque ahora la clave sea correcta

    assert response.status_code == 429
    assert response.json()["error"]["details"]["retry_after_seconds"] > 0
    assert _login(client, "otro@test.com", "x").status_code == 401  # otro email no se bloquea


def test_me_sin_sesion(client: TestClient) -> None:
    assert client.get("/auth/me").status_code == 401


def test_logout_borra_la_cookie(client: TestClient, db: Session) -> None:
    _user(db)
    _login(client, "ana@test.com")

    response = client.post("/auth/logout")

    assert response.status_code == 204
    assert 'r40_session=""' in response.headers["set-cookie"]
    assert client.get("/auth/me").status_code == 401


def test_login_admin(client: TestClient, db: Session) -> None:
    _user(db, role=UserRole.ADMIN)
    response = _login(client, "ana@test.com", admin=True)

    assert response.status_code == 200
    assert response.json()["role"] == "admin"


def test_login_admin_rechaza_clientes_sin_dar_sesion(client: TestClient, db: Session) -> None:
    _user(db)
    response = _login(client, "ana@test.com", admin=True)

    assert response.status_code == 403
    assert "set-cookie" not in response.headers
    assert client.get("/auth/me").status_code == 401


def test_el_usuario_queda_guardado_en_minusculas(client: TestClient, db: Session) -> None:
    client.post("/auth/register", json=REGISTER)

    assert db.scalars(select(User.email)).all() == ["cliente@test.com"]
