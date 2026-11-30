"""Comprobantes: comprobante interno en PDF y facturas electrónicas de ARCA."""

from datetime import date
from decimal import Decimal
from typing import Any

from sqlalchemy import BigInteger, Date, ForeignKey, Index, Numeric, String, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import AuditMixin, Base, IdMixin
from app.models.enums import InvoiceStatus, InvoiceType, enum_type
from app.models.order import Order


class Invoice(IdMixin, AuditMixin, Base):
    __tablename__ = "invoices"
    __table_args__ = (
        # Numeración fiscal única (los comprobantes internos no tienen número de ARCA).
        UniqueConstraint("type", "point_of_sale", "number"),
        # Un pedido no se factura dos veces (los rechazos de ARCA no cuentan).
        Index(
            "uq_invoices_order_id_fiscal",
            "order_id",
            unique=True,
            postgresql_where=text("type <> 'comprobante_interno' AND status <> 'rechazada'"),
        ),
    )

    # RESTRICT: un pedido con comprobantes no se puede borrar.
    order_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("orders.id", ondelete="RESTRICT"), index=True
    )
    type: Mapped[InvoiceType] = mapped_column(enum_type(InvoiceType, "type"))
    status: Mapped[InvoiceStatus] = mapped_column(
        enum_type(InvoiceStatus, "status"),
        default=InvoiceStatus.PENDIENTE,
        server_default=InvoiceStatus.PENDIENTE.value,
    )
    point_of_sale: Mapped[int | None]
    number: Mapped[int | None] = mapped_column(BigInteger)
    total: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    cae: Mapped[str | None] = mapped_column(String(20))
    cae_due_date: Mapped[date | None] = mapped_column(Date)
    # URL o ruta del PDF en el storage.
    pdf_url: Mapped[str | None] = mapped_column(String(500))
    # Respuesta completa de ARCA (observaciones, errores), para diagnóstico.
    arca_response: Mapped[dict[str, Any] | None] = mapped_column(JSONB)

    order: Mapped[Order] = relationship()
