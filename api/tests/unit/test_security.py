from app.core.security import hash_password, verify_password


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
