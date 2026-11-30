"""Ofertas e historial de cambios de precio."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import AuditMixin, Base, IdMixin
from app.models.enums import PriceChangeReason, PromotionScope, PromotionType, enum_type


class Promotion(IdMixin, AuditMixin, Base):
    """Oferta con vigencia [starts_at, ends_at) sobre un producto, variante o categoría.

    `target_id` apunta a la tabla que indique `scope` (no lleva FK porque es
    polimórfico; el servicio valida que exista).
    """

    __tablename__ = "promotions"
    __table_args__ = (
        CheckConstraint("value > 0", name="value_positive"),
        CheckConstraint("type <> 'percentage' OR value <= 100", name="percentage_max_100"),
        CheckConstraint("ends_at > starts_at", name="valid_period"),
        Index("ix_promotions_scope_target_id", "scope", "target_id"),
    )

    name: Mapped[str] = mapped_column(String(120))
    type: Mapped[PromotionType] = mapped_column(enum_type(PromotionType, "type"))
    value: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    scope: Mapped[PromotionScope] = mapped_column(enum_type(PromotionScope, "scope"))
    target_id: Mapped[int] = mapped_column(BigInteger)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    is_active: Mapped[bool] = mapped_column(default=True, server_default=text("true"))


class PriceHistory(IdMixin, Base):
    """Registro inmutable de cada cambio de precio de una variante."""

    __tablename__ = "price_history"

    variant_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("product_variants.id", ondelete="CASCADE"), index=True
    )
    old_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    new_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    reason: Mapped[PriceChangeReason] = mapped_column(enum_type(PriceChangeReason, "reason"))
    user_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
