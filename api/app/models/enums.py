"""Enums del dominio.

Se guardan como VARCHAR + CHECK (no como ENUM nativo de PostgreSQL): agregar un
valor nuevo es una migración simple que reemplaza el CHECK, sin ALTER TYPE.
"""

from enum import StrEnum

from sqlalchemy import Enum


def enum_type(enum_cls: type[StrEnum], name: str) -> Enum:
    """Columna VARCHAR que guarda el `.value` del enum, con CHECK `ck_<tabla>_<name>`."""
    return Enum(
        enum_cls,
        name=name,
        native_enum=False,
        create_constraint=True,
        length=30,
        validate_strings=True,
        values_callable=lambda members: [member.value for member in members],
    )


class UserRole(StrEnum):
    CLIENTE = "cliente"
    ADMIN = "admin"


class CondicionIva(StrEnum):
    CONSUMIDOR_FINAL = "consumidor_final"
    RESPONSABLE_INSCRIPTO = "responsable_inscripto"
    MONOTRIBUTO = "monotributo"
    EXENTO = "exento"


class CategoryStatus(StrEnum):
    ACTIVA = "activa"
    OCULTA = "oculta"
    PROXIMAMENTE = "proximamente"


class ProductStatus(StrEnum):
    ACTIVO = "activo"
    OCULTO = "oculto"
    PROXIMAMENTE = "proximamente"


class PromotionType(StrEnum):
    PERCENTAGE = "percentage"
    FIXED = "fixed"


class PromotionScope(StrEnum):
    PRODUCT = "product"
    VARIANT = "variant"
    CATEGORY = "category"


class PriceChangeReason(StrEnum):
    INDIVIDUAL = "individual"
    MASIVO = "masivo"


class OrderStatus(StrEnum):
    PENDIENTE_PAGO = "pendiente_pago"
    PAGADO = "pagado"
    EN_PREPARACION = "en_preparacion"
    ENVIADO = "enviado"
    ENTREGADO = "entregado"
    CANCELADO = "cancelado"


class PaymentMethod(StrEnum):
    MERCADOPAGO = "mercadopago"
    TRANSFERENCIA = "transferencia"


class PaymentStatus(StrEnum):
    """Mismos valores que usa Mercado Pago (la transferencia usa pending/approved)."""

    PENDING = "pending"
    IN_PROCESS = "in_process"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"
    CHARGED_BACK = "charged_back"


class ShippingMethod(StrEnum):
    ANDREANI = "andreani"
    CORREO_ARGENTINO = "correo_argentino"
    TARIFA_ZONA = "tarifa_zona"
    RETIRO_LOCAL = "retiro_local"


class ShipmentStatus(StrEnum):
    PENDIENTE = "pendiente"
    EN_CAMINO = "en_camino"
    ENTREGADO = "entregado"


class InvoiceType(StrEnum):
    COMPROBANTE_INTERNO = "comprobante_interno"
    A = "A"
    B = "B"
    C = "C"


class InvoiceStatus(StrEnum):
    PENDIENTE = "pendiente"
    EMITIDA = "emitida"
    RECHAZADA = "rechazada"
