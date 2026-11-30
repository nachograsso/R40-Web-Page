"""Contenido editable desde el admin: tarifas de envío por zona, FAQ y configuración."""

from decimal import Decimal
from typing import Any

from sqlalchemy import CheckConstraint, Numeric, SmallInteger, String, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import AuditMixin, Base, IdMixin


class ShippingRate(IdMixin, AuditMixin, Base):
    """Tarifa por rango de códigos postales (plan B si no hay API de envíos)."""

    __tablename__ = "shipping_rates"
    __table_args__ = (
        CheckConstraint(
            "postal_code_from BETWEEN 1000 AND 9999 AND postal_code_to BETWEEN 1000 AND 9999",
            name="postal_code_range",
        ),
        CheckConstraint("postal_code_from <= postal_code_to", name="postal_code_order"),
        CheckConstraint("price >= 0", name="price_non_negative"),
    )

    zone: Mapped[str] = mapped_column(String(80))
    # Códigos postales numéricos de 4 dígitos (el CPA "S2300ABC" se reduce a 2300).
    postal_code_from: Mapped[int]
    postal_code_to: Mapped[int]
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    delivery_days_min: Mapped[int | None] = mapped_column(SmallInteger)
    delivery_days_max: Mapped[int | None] = mapped_column(SmallInteger)
    is_active: Mapped[bool] = mapped_column(default=True, server_default=text("true"))


class FaqItem(IdMixin, AuditMixin, Base):
    __tablename__ = "faq_items"

    question: Mapped[str] = mapped_column(String(300))
    answer: Mapped[str] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    is_active: Mapped[bool] = mapped_column(default=True, server_default=text("true"))


class Setting(IdMixin, AuditMixin, Base):
    """Configuración general clave → valor JSON (WhatsApp, datos bancarios, textos...).

    El esquema de cada clave lo valida la API con Pydantic antes de guardar.
    """

    __tablename__ = "settings"

    key: Mapped[str] = mapped_column(String(60), unique=True)
    value: Mapped[Any] = mapped_column(JSONB)
