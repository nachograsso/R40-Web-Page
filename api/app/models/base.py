"""Base declarativa y mixins comunes a todos los modelos."""

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Identity, MetaData, func
from sqlalchemy.orm import DeclarativeBase, Mapped, declared_attr, mapped_column

# Nombres de constraints estables: Alembic los necesita para poder borrarlos o
# modificarlos en migraciones posteriores.
NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class IdMixin:
    """Clave primaria BIGINT autoincremental (IDENTITY de PostgreSQL)."""

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)


class AuditMixin:
    """Trazabilidad: cuándo y quién creó o modificó por última vez cada registro.

    `created_by` y `updated_by` los completa el listener de `app.models.audit`
    a partir del usuario guardado en la sesión con `set_audit_user`.
    """

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    @declared_attr
    def created_by(cls) -> Mapped[int | None]:
        return mapped_column(BigInteger, ForeignKey("users.id", ondelete="SET NULL"))

    @declared_attr
    def updated_by(cls) -> Mapped[int | None]:
        return mapped_column(BigInteger, ForeignKey("users.id", ondelete="SET NULL"))
