"""Modelos de SQLAlchemy.

Importar acá cada módulo de modelos para que `Base.metadata` los registre
(Alembic usa este metadata para autogenerar migraciones).
"""

from app.models import audit  # noqa: F401  (registra el listener de auditoría)
from app.models.base import AuditMixin, Base, IdMixin
from app.models.catalog import Category, Product, ProductImage, ProductVariant
from app.models.user import Address, User

__all__ = [
    "Address",
    "AuditMixin",
    "Base",
    "Category",
    "IdMixin",
    "Product",
    "ProductImage",
    "ProductVariant",
    "User",
]
