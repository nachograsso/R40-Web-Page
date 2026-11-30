"""Mi cuenta: perfil y direcciones."""

from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import User
from app.models.enums import UserRole
from tests.factories import make_address, make_user

Login = Callable[[User], TestClient]
ADDRESS = {
    "street": "Bv. Lehmann",
    "number": "450",
    "city": "Rafaela",
    "province": "Santa Fe",
    "postal_code": "s2300abc",
}


@pytest.fixture
def user(db: Session) -> User:
    return make_user(db, first_name="Ana")


@pytest.fixture
def client_user(login_as: Login, user: User) -> TestClient:
    return login_as(user)


def test_perfil_requiere_sesion(client: TestClient) -> None:
    assert client.get("/users/me").status_code == 401


def test_editar_perfil(client_user: TestClient) -> None:
    response = client_user.patch(
        "/users/me",
        json={"phone": "3492 608593", "dni_cuit": "20-12345678-6", "condicion_iva": "monotributo"},
    )

    assert response.status_code == 200
    body = response.json()
    assert (body["phone"], body["dni_cuit"], body["condicion_iva"]) == (
        "3492 608593",
        "20123456786",
        "monotributo",
    )
    assert body["first_name"] == "Ana"  # lo omitido no cambia


@pytest.mark.parametrize(
    "payload",
    [{"email": "otro@test.com"}, {"role": "admin"}, {"first_name": None}, {"dni_cuit": "1"}],
)
def test_no_se_puede_cambiar_email_ni_rol_ni_dejar_vacios(
    client_user: TestClient, user: User, payload: dict
) -> None:
    assert client_user.patch("/users/me", json=payload).status_code == 422
    assert user.role is UserRole.CLIENTE


def test_la_primera_direccion_queda_por_defecto(client_user: TestClient) -> None:
    response = client_user.post("/users/me/addresses", json=ADDRESS)

    assert response.status_code == 201
    assert response.json()["is_default"] is True
    assert response.json()["postal_code"] == "S2300ABC"


def test_marcar_otra_como_default_desmarca_la_anterior(client_user: TestClient) -> None:
    first = client_user.post("/users/me/addresses", json=ADDRESS).json()
    second = client_user.post("/users/me/addresses", json=ADDRESS | {"is_default": True}).json()

    addresses = client_user.get("/users/me/addresses").json()

    assert [(a["id"], a["is_default"]) for a in addresses] == [
        (second["id"], True),
        (first["id"], False),
    ]


def test_editar_direccion_y_marcarla_por_defecto(client_user: TestClient) -> None:
    client_user.post("/users/me/addresses", json=ADDRESS)
    other = client_user.post("/users/me/addresses", json=ADDRESS).json()

    response = client_user.patch(
        f"/users/me/addresses/{other['id']}", json={"floor_apt": "2B", "is_default": True}
    )

    assert response.json()["floor_apt"] == "2B"
    assert [a["is_default"] for a in client_user.get("/users/me/addresses").json()] == [
        True,
        False,
    ]


def test_borrar_la_default_promueve_otra(client_user: TestClient) -> None:
    default = client_user.post("/users/me/addresses", json=ADDRESS).json()
    other = client_user.post("/users/me/addresses", json=ADDRESS).json()

    assert client_user.delete(f"/users/me/addresses/{default['id']}").status_code == 204

    remaining = client_user.get("/users/me/addresses").json()
    assert [(a["id"], a["is_default"]) for a in remaining] == [(other["id"], True)]


def test_no_se_ven_ni_tocan_direcciones_de_otro_usuario(
    client_user: TestClient, db: Session
) -> None:
    ajena = make_address(db, user=make_user(db), is_default=True)

    assert client_user.get("/users/me/addresses").json() == []
    assert client_user.patch(f"/users/me/addresses/{ajena.id}", json={}).status_code == 404
    assert client_user.delete(f"/users/me/addresses/{ajena.id}").status_code == 404


@pytest.mark.parametrize(
    "payload",
    [ADDRESS | {"postal_code": "23"}, ADDRESS | {"street": ""}, {"street": "Sin ciudad"}],
)
def test_direccion_invalida(client_user: TestClient, payload: dict) -> None:
    assert client_user.post("/users/me/addresses", json=payload).status_code == 422
