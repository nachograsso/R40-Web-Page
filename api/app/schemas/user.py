"""Esquemas del perfil y las direcciones del usuario."""

from typing import Annotated, ClassVar, Self

from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator

from app.models.enums import CondicionIva, UserRole
from app.schemas.auth import DniCuit, Name, Phone, RegisterIn

Street = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
StreetNumber = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10)]
FloorApt = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20)]
City = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Province = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]

# Código postal de 4 dígitos o CPA (ej. S2300ABC).
PostalCode = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, to_upper=True, pattern=r"^(\d{4}|[A-Za-z]\d{4}[A-Za-z]{3})$"
    ),
]


class PartialUpdate(BaseModel):
    """PATCH: los campos omitidos no cambian; los obligatorios no aceptan null."""

    model_config = ConfigDict(extra="forbid")
    required_fields: ClassVar[tuple[str, ...]] = ()

    @model_validator(mode="after")
    def _reject_null_required(self) -> Self:
        for name in self.required_fields:
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f"{name} no puede quedar vacío")
        return self


class ProfileUpdateIn(PartialUpdate):
    """Datos editables por el propio usuario: email y rol no se pueden cambiar acá."""

    required_fields = ("first_name", "last_name", "condicion_iva")

    first_name: Name | None = None
    last_name: Name | None = None
    phone: Phone | None = None
    dni_cuit: DniCuit | None = None
    condicion_iva: CondicionIva | None = None


class AddressIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    street: Street
    number: StreetNumber
    floor_apt: FloorApt | None = None
    city: City
    province: Province
    postal_code: PostalCode
    is_default: bool = False


class AddressUpdateIn(PartialUpdate):
    required_fields = ("street", "number", "city", "province", "postal_code", "is_default")

    street: Street | None = None
    number: StreetNumber | None = None
    floor_apt: FloorApt | None = None
    city: City | None = None
    province: Province | None = None
    postal_code: PostalCode | None = None
    is_default: bool | None = None


class AddressOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    street: str
    number: str
    floor_apt: str | None
    city: str
    province: str
    postal_code: str
    is_default: bool


class AdminUserCreateIn(RegisterIn):
    """Alta desde el panel: a diferencia del registro público, puede crear admins."""

    model_config = ConfigDict(extra="forbid")

    role: UserRole = UserRole.CLIENTE


class AdminUserUpdateIn(PartialUpdate):
    required_fields = ("is_active",)

    is_active: bool | None = None
