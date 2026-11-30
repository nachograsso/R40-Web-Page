import pytest

from app.services.validators import is_valid_cuit, normalize_dni_cuit


@pytest.mark.parametrize("cuit", ["20123456786", "30500010912", "27000000006"])
def test_cuit_valido(cuit: str) -> None:
    assert is_valid_cuit(cuit)


@pytest.mark.parametrize("cuit", ["20123456785", "2012345678", "2012345678a", ""])
def test_cuit_invalido(cuit: str) -> None:
    assert not is_valid_cuit(cuit)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("30.111.222", "30111222"),
        ("1234567", "1234567"),
        ("20-12345678-6", "20123456786"),
        (" 20 12345678 6 ", "20123456786"),
    ],
)
def test_normaliza_dni_y_cuit(value: str, expected: str) -> None:
    assert normalize_dni_cuit(value) == expected


@pytest.mark.parametrize("value", ["123456", "123456789", "20123456785", "abc"])
def test_rechaza_documentos_invalidos(value: str) -> None:
    with pytest.raises(ValueError, match="DNI"):
        normalize_dni_cuit(value)
