"""Pagos de un pedido (Mercado Pago o transferencia)."""

from decimal import Decimal
from typing import Any

from sqlalchemy import BigInteger, ForeignKey, Numeric, String, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import AuditMixin, Base, IdMixin
from app.models.enums import PaymentMethod, PaymentStatus, enum_type
from app.models.order import Order


class Payment(IdMixin, AuditMixin, Base):
    __tablename__ = "payments"

    order_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("orders.id", ondelete="CASCADE"), index=True
    )
    method: Mapped[PaymentMethod] = mapped_column(enum_type(PaymentMethod, "method"))
    status: Mapped[PaymentStatus] = mapped_column(
        enum_type(PaymentStatus, "status"),
        default=PaymentStatus.PENDING,
        server_default=PaymentStatus.PENDING.value,
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    mp_preference_id: Mapped[str | None] = mapped_column(String(100))
    # Único: garantiza que una misma notificación no genere dos pagos.
    mp_payment_id: Mapped[str | None] = mapped_column(String(50), unique=True)
    # Cada notificación del webhook tal como llegó (trazabilidad).
    raw_notifications: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, default=list, server_default=text("'[]'::jsonb")
    )

    order: Mapped[Order] = relationship(back_populates="payments")
