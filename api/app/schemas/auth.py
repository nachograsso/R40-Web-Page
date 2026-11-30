"""Esquemas de entrada y salida de autenticación y usuarios."""

from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, StringConstraints

from app.models.enums import CondicionIva, UserRole
from app.services.validators import normalize_dni_cuit

Email = Annotated[EmailStr, AfterValidator(lambda value: value.strip().lower())]
Password = Annotated[str, Field(min_length=8, max_length=128)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Phone = Annotated[str, StringConstraints(strip_whitespace=True, min_length=6, max_length=30)]
DniCuit = Annotated[str, AfterValidator(normalize_dni_cuit)]


class RegisterIn(BaseModel):
    # Sin `role`: cualquier campo extra (como role=admin) se ignora.
    email: Email
    password: Password
    first_name: Name
    last_name: Name
    phone: Phone | None = None
    dni_cuit: DniCuit | None = None
    condicion_iva: CondicionIva = CondicionIva.CONSUMIDOR_FINAL


class LoginIn(BaseModel):
    email: Email
    password: Annotated[str, Field(min_length=1, max_length=128)]


class ForgotPasswordIn(BaseModel):
    email: Email


class ResetPasswordIn(BaseModel):
    token: Annotated[str, Field(min_length=1, max_length=200)]
    password: Password


class MessageOut(BaseModel):
    message: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    first_name: str
    last_name: str
    phone: str | None
    dni_cuit: str | None
    condicion_iva: CondicionIva
    role: UserRole
    is_active: bool
