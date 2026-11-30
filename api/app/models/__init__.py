"""Modelos de SQLAlchemy.

Importar acá cada módulo de modelos para que `Base.metadata` los registre
(Alembic usa este metadata para autogenerar migraciones).
"""

from app.models import audit  # noqa: F401  (registra el listener de auditoría)
from app.models.audit_log import AuditLog
from app.models.base import AuditMixin, Base, IdMixin
from app.models.cart import Cart, CartItem
from app.models.catalog import Category, Product, ProductImage, ProductVariant
from app.models.content import FaqItem, Setting, ShippingRate
from app.models.invoice import Invoice
from app.models.order import Order, OrderItem
from app.models.password_reset import PasswordResetToken
from app.models.payment import Payment
from app.models.pricing import PriceHistory, Promotion
from app.models.shipment import Shipment
from app.models.user import Address, User

__all__ = [
    "Address",
    "AuditLog",
    "AuditMixin",
    "Base",
    "Cart",
    "CartItem",
    "Category",
    "FaqItem",
    "IdMixin",
    "Invoice",
    "Order",
    "OrderItem",
    "PasswordResetToken",
    "Payment",
    "PriceHistory",
    "Product",
    "ProductImage",
    "ProductVariant",
    "Promotion",
    "Setting",
    "Shipment",
    "ShippingRate",
    "User",
]
