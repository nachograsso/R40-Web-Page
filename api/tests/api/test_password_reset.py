"""Recuperación de contraseña por email."""

import re
from datetime import UTC, datetime, timedelta

import time_machine
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.integrations.email import FakeEmailSender
from tests.factories import make_user

NEW_PASSWORD = "clave-nueva-456"
GENERIC = "Si el email está registrado, te enviamos un link para cambiar la contraseña."


def _request(client: TestClient, email: str = "ana@test.com") -> dict:
    response = client.post("/auth/forgot-password", json={"email": email})
    assert response.status_code == 200
    return response.json()


def _token_from(outbox: FakeEmailSender) -> str:
    match = re.search(r"/reset-password\?token=([\w-]+)", outbox.sent[-1].html)
    assert match, "el email no tiene el link"
    return match.group(1)


def _reset(client: TestClient, token: str, password: str = NEW_PASSWORD):
    return client.post("/auth/reset-password", json={"token": token, "password": password})


def test_envia_el_link_y_permite_cambiar_la_contrasena(
    client: TestClient, db: Session, outbox: FakeEmailSender
) -> None:
    user = make_user(db, email="ana@test.com", first_name="Ana")

    assert _request(client, "ANA@test.com") == {"message": GENERIC}
    assert len(outbox.sent) == 1
    email = outbox.sent[0]
    assert email.to == "ana@test.com"
    assert "Hola Ana" in email.html
    assert "http://localhost:5173/reset-password?token=" in email.html

    response = _reset(client, _token_from(outbox))

    assert response.status_code == 200
    db.refresh(user)
    assert verify_password(NEW_PASSWORD, user.password_hash)
    login = client.post("/auth/login", json={"email": "ana@test.com", "password": NEW_PASSWORD})
    assert login.status_code == 200


def test_email_inexistente_responde_igual_y_no_envia(
    client: TestClient, outbox: FakeEmailSender
) -> None:
    assert _request(client, "nadie@test.com") == {"message": GENERIC}
    assert outbox.sent == []


def test_usuario_desactivado_no_recibe_link(
    client: TestClient, db: Session, outbox: FakeEmailSender
) -> None:
    make_user(db, email="ana@test.com", is_active=False)
    _request(client)
    assert outbox.sent == []


def test_el_link_vence_a_la_hora(client: TestClient, db: Session, outbox: FakeEmailSender) -> None:
    make_user(db, email="ana@test.com")
    start = datetime.now(UTC)
    with time_machine.travel(start, tick=False):
        _request(client)
    with time_machine.travel(start + timedelta(minutes=61), tick=False):
        response = _reset(client, _token_from(outbox))

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_reset_token"


def test_el_link_se_usa_una_sola_vez(
    client: TestClient, db: Session, outbox: FakeEmailSender
) -> None:
    make_user(db, email="ana@test.com")
    _request(client)
    token = _token_from(outbox)

    assert _reset(client, token).status_code == 200
    assert _reset(client, token, "otra-clave-789").status_code == 400


def test_pedir_un_link_nuevo_invalida_el_anterior(
    client: TestClient, db: Session, outbox: FakeEmailSender
) -> None:
    make_user(db, email="ana@test.com")
    _request(client)
    first = _token_from(outbox)
    _request(client)
    second = _token_from(outbox)

    assert _reset(client, first).status_code == 400
    assert _reset(client, second).status_code == 200


def test_token_inventado(client: TestClient) -> None:
    assert _reset(client, "no-existe").status_code == 400


def test_la_nueva_contrasena_tambien_se_valida(
    client: TestClient, db: Session, outbox: FakeEmailSender
) -> None:
    user = make_user(db, email="ana@test.com", password_hash=hash_password("clave-vieja-123"))
    _request(client)

    assert _reset(client, _token_from(outbox), "corta").status_code == 422
    db.refresh(user)
    assert verify_password("clave-vieja-123", user.password_hash)
