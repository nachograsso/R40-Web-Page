from datetime import UTC, datetime, timedelta

import jwt
import pytest
import time_machine
from pydantic import ValidationError

from app.core.config import Settings
from app.core.security import (
    InvalidTokenError,
    create_access_token,
    decode_token,
    hash_password,
    verify_password,
)

SETTINGS = Settings(_env_file=None, environment="test", jwt_expire_minutes=60)


def test_hash_es_argon2_y_no_contiene_la_contrasena() -> None:
    hashed = hash_password("clave-segura-123")

    assert hashed.startswith("$argon2id$")
    assert "clave-segura-123" not in hashed


def test_verifica_la_contrasena_correcta() -> None:
    assert verify_password("clave-segura-123", hash_password("clave-segura-123"))


def test_rechaza_una_contrasena_incorrecta() -> None:
    assert not verify_password("otra-clave", hash_password("clave-segura-123"))


def test_dos_hashes_de_la_misma_contrasena_son_distintos() -> None:
    assert hash_password("clave") != hash_password("clave")


def test_token_valido_devuelve_el_usuario() -> None:
    assert decode_token(create_access_token(42, SETTINGS), SETTINGS) == 42


def test_token_vencido() -> None:
    start = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)
    with time_machine.travel(start, tick=False):
        token = create_access_token(42, SETTINGS)
    with time_machine.travel(start + timedelta(minutes=59), tick=False):
        assert decode_token(token, SETTINGS) == 42
    with (
        time_machine.travel(start + timedelta(minutes=61), tick=False),
        pytest.raises(InvalidTokenError),
    ):
        decode_token(token, SETTINGS)


def test_token_con_firma_de_otra_clave() -> None:
    other = Settings(_env_file=None, environment="test", jwt_secret="x" * 40)
    with pytest.raises(InvalidTokenError):
        decode_token(create_access_token(42, other), SETTINGS)


def test_token_manipulado() -> None:
    header, payload, signature = create_access_token(42, SETTINGS).split(".")
    forged = jwt.encode({"sub": "1", "iat": 0, "exp": 9999999999}, "o" * 40, algorithm="HS256")
    with pytest.raises(InvalidTokenError):
        decode_token(f"{header}.{forged.split('.')[1]}.{signature}", SETTINGS)


@pytest.mark.parametrize("token", ["", "basura", "a.b.c"])
def test_token_mal_formado(token: str) -> None:
    with pytest.raises(InvalidTokenError):
        decode_token(token, SETTINGS)


@pytest.mark.parametrize("environment", ["staging", "production"])
def test_jwt_secret_obligatorio_al_desplegar(environment: str) -> None:
    with pytest.raises(ValidationError, match="JWT_SECRET"):
        Settings(_env_file=None, environment=environment)
    with pytest.raises(ValidationError, match="JWT_SECRET"):
        Settings(_env_file=None, environment=environment, jwt_secret="corta")

    settings = Settings(_env_file=None, environment=environment, jwt_secret="s" * 32)
    assert settings.cookie_secure is True


def test_en_local_la_cookie_no_exige_https() -> None:
    assert Settings(_env_file=None, environment="local").cookie_secure is False
