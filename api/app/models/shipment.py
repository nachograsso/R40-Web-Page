"""Envío de un pedido: empresa, costo y número de seguimiento."""

from decimal import Decimal

from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import AuditMixin, Base, IdMixin
from app.models.enums import ShipmentStatus, enum_type
from app.models.order import Order


class Shipment(IdMixin, AuditMixin, Base):
    __tablename__ = "shipments"
    __table_args__ = (CheckConstraint("cost >= 0", name="cost_non_negative"),)

    # Un envío por pedido.
    order_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("orders.id", ondelete="CASCADE"), unique=True
    )
    carrier: Mapped[str] = mapped_column(String(50))
    cost: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    tracking_number: Mapped[str | None] = mapped_column(String(100))
    status: Mapped[ShipmentStatus] = mapped_column(
        enum_type(ShipmentStatus, "status"),
        default=ShipmentStatus.PENDIENTE,
        server_default=ShipmentStatus.PENDIENTE.value,
    )

    order: Mapped[Order] = relationship(back_populates="shipment")
