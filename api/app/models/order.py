"""Pedidos e ítems (con copia de precios al momento de comprar)."""

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import AuditMixin, Base, IdMixin
from app.models.enums import (
    CondicionIva,
    OrderStatus,
    PaymentMethod,
    ShippingMethod,
    enum_type,
)
from app.models.user import User

if TYPE_CHECKING:
    from app.models.payment import Payment
    from app.models.shipment import Shipment

Money = Numeric(12, 2)


class Order(IdMixin, AuditMixin, Base):
    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint(
            "subtotal >= 0 AND discount >= 0 AND shipping_cost >= 0 AND total >= 0",
            name="amounts_non_negative",
        ),
        Index("ix_orders_created_at", "created_at"),
    )

    # Número legible para el cliente (ej. R40-000123).
    number: Mapped[str] = mapped_column(String(20), unique=True)
    # Nulo en compras como invitado.
    user_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="SET NULL"), index=True
    )

    # Datos del comprador copiados al momento de la compra.
    buyer_first_name: Mapped[str] = mapped_column(String(80))
    buyer_last_name: Mapped[str] = mapped_column(String(80))
    buyer_email: Mapped[str] = mapped_column(String(255), index=True)
    buyer_phone: Mapped[str] = mapped_column(String(30))
    buyer_dni_cuit: Mapped[str] = mapped_column(String(11))
    buyer_condicion_iva: Mapped[CondicionIva] = mapped_column(
        enum_type(CondicionIva, "buyer_condicion_iva")
    )

    status: Mapped[OrderStatus] = mapped_column(
        enum_type(OrderStatus, "status"),
        default=OrderStatus.PENDIENTE_PAGO,
        server_default=OrderStatus.PENDIENTE_PAGO.value,
        index=True,
    )
    subtotal: Mapped[Decimal] = mapped_column(Money)
    discount: Mapped[Decimal] = mapped_column(Money, default=0, server_default=text("0"))
    shipping_cost: Mapped[Decimal] = mapped_column(Money, default=0, server_default=text("0"))
    total: Mapped[Decimal] = mapped_column(Money)

    payment_method: Mapped[PaymentMethod | None] = mapped_column(
        enum_type(PaymentMethod, "payment_method")
    )
    shipping_method: Mapped[ShippingMethod] = mapped_column(
        enum_type(ShippingMethod, "shipping_method")
    )
    # Copia de la dirección de envío; nula si es retiro en local.
    shipping_address: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    # Vencimiento de la reserva de stock mientras el pedido está impago.
    reserved_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user: Mapped[User | None] = relationship(foreign_keys=[user_id])
    items: Mapped[list["OrderItem"]] = relationship(
        back_populates="order", cascade="all, delete-orphan", order_by="OrderItem.id"
    )
    payments: Mapped[list["Payment"]] = relationship(
        back_populates="order", cascade="all, delete-orphan", order_by="Payment.id"
    )
    shipment: Mapped["Shipment | None"] = relationship(
        back_populates="order", cascade="all, delete-orphan"
    )


class OrderItem(IdMixin, AuditMixin, Base):
    """Copia del producto al momento de comprar: un cambio posterior no altera la venta."""

    __tablename__ = "order_items"
    __table_args__ = (CheckConstraint("quantity > 0", name="quantity_positive"),)

    order_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("orders.id", ondelete="CASCADE"), index=True
    )
    variant_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("product_variants.id", ondelete="SET NULL")
    )
    product_name: Mapped[str] = mapped_column(String(150))
    variant_description: Mapped[str | None] = mapped_column(String(100))
    sku: Mapped[str] = mapped_column(String(40))
    unit_price: Mapped[Decimal] = mapped_column(Money)
    unit_price_final: Mapped[Decimal] = mapped_column(Money)
    quantity: Mapped[int]
    subtotal: Mapped[Decimal] = mapped_column(Money)

    order: Mapped[Order] = relationship(back_populates="items")
