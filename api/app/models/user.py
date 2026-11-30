"""Usuarios (clientes y administradores) y sus direcciones de envío."""

from sqlalchemy import BigInteger, ForeignKey, Index, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import AuditMixin, Base, IdMixin
from app.models.enums import CondicionIva, UserRole, enum_type


class User(IdMixin, AuditMixin, Base):
    __tablename__ = "users"

    # Se guarda siempre en minúsculas (lo normaliza el servicio de usuarios).
    email: Mapped[str] = mapped_column(String(255), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    first_name: Mapped[str] = mapped_column(String(80))
    last_name: Mapped[str] = mapped_column(String(80))
    phone: Mapped[str | None] = mapped_column(String(30))
    dni_cuit: Mapped[str | None] = mapped_column(String(11))
    condicion_iva: Mapped[CondicionIva] = mapped_column(
        enum_type(CondicionIva, "condicion_iva"),
        default=CondicionIva.CONSUMIDOR_FINAL,
        server_default=CondicionIva.CONSUMIDOR_FINAL.value,
    )
    role: Mapped[UserRole] = mapped_column(
        enum_type(UserRole, "role"), default=UserRole.CLIENTE, server_default=UserRole.CLIENTE.value
    )
    is_active: Mapped[bool] = mapped_column(default=True, server_default=text("true"))

    addresses: Mapped[list["Address"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        foreign_keys="Address.user_id",
    )


class Address(IdMixin, AuditMixin, Base):
    __tablename__ = "addresses"
    __table_args__ = (
        # Como máximo una dirección por defecto por usuario.
        Index(
            "uq_addresses_user_id_default",
            "user_id",
            unique=True,
            postgresql_where=text("is_default"),
        ),
    )

    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    street: Mapped[str] = mapped_column(String(120))
    number: Mapped[str] = mapped_column(String(10))
    floor_apt: Mapped[str | None] = mapped_column(String(20))
    city: Mapped[str] = mapped_column(String(80))
    province: Mapped[str] = mapped_column(String(50))
    postal_code: Mapped[str] = mapped_column(String(10))
    is_default: Mapped[bool] = mapped_column(default=False, server_default=text("false"))

    user: Mapped[User] = relationship(back_populates="addresses", foreign_keys=[user_id])
