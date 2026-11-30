"""Datos de prueba. Cada función agrega el objeto a la sesión, hace flush y lo devuelve."""

from decimal import Decimal
from itertools import count
from typing import Any, TypeVar

from sqlalchemy.orm import Session

from app.models import Address, Category, Product, ProductVariant, User
from app.models.enums import CategoryStatus, ProductStatus, UserRole

_seq = count(1)

T = TypeVar("T")


def _save(db: Session, obj: T) -> T:
    db.add(obj)
    db.flush()
    return obj


def make_user(db: Session, *, role: UserRole = UserRole.CLIENTE, **kwargs: Any) -> User:
    n = next(_seq)
    data: dict[str, Any] = {
        "email": f"usuario{n}@test.com",
        "password_hash": "hash-de-prueba",
        "first_name": "Usuario",
        "last_name": f"Prueba {n}",
        "role": role,
    }
    return _save(db, User(**(data | kwargs)))


def make_address(db: Session, *, user: User | None = None, **kwargs: Any) -> Address:
    data: dict[str, Any] = {
        "street": "Bv. Roca",
        "number": "123",
        "city": "Rafaela",
        "province": "Santa Fe",
        "postal_code": "2300",
    }
    return _save(db, Address(user=user or make_user(db), **(data | kwargs)))


def make_category(
    db: Session, *, status: CategoryStatus = CategoryStatus.ACTIVA, **kwargs: Any
) -> Category:
    n = next(_seq)
    data: dict[str, Any] = {"name": f"Categoría {n}", "slug": f"categoria-{n}", "status": status}
    return _save(db, Category(**(data | kwargs)))


def make_product(
    db: Session,
    *,
    category: Category | None = None,
    status: ProductStatus = ProductStatus.ACTIVO,
    **kwargs: Any,
) -> Product:
    n = next(_seq)
    data: dict[str, Any] = {"name": f"Producto {n}", "slug": f"producto-{n}", "status": status}
    return _save(db, Product(category=category or make_category(db), **(data | kwargs)))


def make_variant(
    db: Session,
    *,
    product: Product | None = None,
    price: Decimal | str = "1000.00",
    stock: int = 10,
    **kwargs: Any,
) -> ProductVariant:
    n = next(_seq)
    data: dict[str, Any] = {"sku": f"SKU-{n:05d}", "price": Decimal(price), "stock": stock}
    return _save(db, ProductVariant(product=product or make_product(db), **(data | kwargs)))
