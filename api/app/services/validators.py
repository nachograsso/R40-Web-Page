"""Validaciones de datos argentinos reutilizables en los esquemas."""

import re

_CUIT_WEIGHTS = (5, 4, 3, 2, 7, 6, 5, 4, 3, 2)


def is_valid_cuit(cuit: str) -> bool:
    """CUIT/CUIL de 11 dígitos con dígito verificador (módulo 11)."""
    if not re.fullmatch(r"\d{11}", cuit):
        return False
    total = sum(int(d) * w for d, w in zip(cuit[:10], _CUIT_WEIGHTS, strict=True))
    check = 11 - total % 11
    check = {11: 0, 10: 9}.get(check, check)
    return check == int(cuit[10])


def normalize_dni_cuit(value: str) -> str:
    """Quita puntos, guiones y espacios; acepta DNI (7-8 dígitos) o CUIT válido.

    Lanza ValueError con un mensaje para el usuario si no es válido.
    """
    digits = re.sub(r"[\s.\-]", "", value)
    if re.fullmatch(r"\d{7,8}", digits):
        return digits
    if len(digits) == 11 and is_valid_cuit(digits):
        return digits
    raise ValueError("Ingresá un DNI de 7 u 8 dígitos o un CUIT/CUIL válido de 11 dígitos")
