"""Carga inicial: categorías, productos del sitio anterior, configuración y admin.

Uso (desde api/, con la base migrada):
    python -m scripts.seed

Es idempotente y **no pisa datos existentes**: solo crea lo que falta (por slug,
SKU, clave de configuración o email). Así se puede correr en producción sin
deshacer precios, stock o textos que el administrador ya editó.
"""

import json
import logging
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

from pydantic import TypeAdapter, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import SessionLocal
from app.core.security import hash_password
from app.models import Category, Product, ProductVariant, Setting, User
from app.models.enums import CategoryStatus, ProductStatus, UserRole
from app.schemas.auth import Email, Password

DATA_FILE = Path(__file__).with_name("seed_data.json")

logger = logging.getLogger("seed")


@dataclass
class SeedResult:
    categories: int = 0
    products: int = 0
    settings: int = 0
    admin_created: bool = False


def load_data(path: Path = DATA_FILE) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _seed_categories(db: Session, data: dict[str, Any], result: SeedResult) -> None:
    existing = set(db.scalars(select(Category.slug)))
    for item in data["categories"]:
        if item["slug"] in existing:
            continue
        db.add(
            Category(
                name=item["name"],
                slug=item["slug"],
                description=item["description"],
                status=CategoryStatus(item["status"]),
                sort_order=item["sort_order"],
            )
        )
        result.categories += 1
    db.flush()


def _seed_products(db: Session, data: dict[str, Any], result: SeedResult) -> None:
    category = db.scalars(select(Category).where(Category.slug == data["product_category"])).one()
    existing_slugs = set(db.scalars(select(Product.slug)))
    existing_skus = set(db.scalars(select(ProductVariant.sku)))

    for item in data["products"]:
        if item["slug"] in existing_slugs or item["sku"] in existing_skus:
            continue
        product = Product(
            name=item["name"],
            slug=item["slug"],
            description=data["description_template"].format(**item),
            category=category,
            status=ProductStatus.ACTIVO,
        )
        # Producto sin talles ni colores: una única variante con el código del sitio viejo.
        product.variants.append(
            ProductVariant(
                sku=item["sku"], price=Decimal(item["price"]), stock=data["initial_stock"]
            )
        )
        db.add(product)
        result.products += 1
    db.flush()


def _seed_settings(db: Session, data: dict[str, Any], result: SeedResult) -> None:
    existing = set(db.scalars(select(Setting.key)))
    for key, value in data["settings"].items():
        if key not in existing:
            db.add(Setting(key=key, value=value))
            result.settings += 1
    db.flush()


def _seed_admin(db: Session, email: str | None, password: str | None, result: SeedResult) -> None:
    if not email or not password:
        logger.warning("SEED_ADMIN_EMAIL / SEED_ADMIN_PASSWORD sin definir: no se crea el admin")
        return
    # Mismas reglas que el login: un admin con email o clave inválidos no podría entrar.
    try:
        email = TypeAdapter(Email).validate_python(email)
        TypeAdapter(Password).validate_python(password)
    except ValidationError as exc:
        raise ValueError(f"SEED_ADMIN_EMAIL o SEED_ADMIN_PASSWORD inválidos: {exc}") from exc
    if db.scalar(select(User.id).where(User.email == email)) is not None:
        return
    db.add(
        User(
            email=email,
            password_hash=hash_password(password),
            first_name="Administrador",
            last_name="R40",
            role=UserRole.ADMIN,
        )
    )
    db.flush()
    result.admin_created = True


def run_seed(
    db: Session,
    data: dict[str, Any],
    admin_email: str | None = None,
    admin_password: str | None = None,
) -> SeedResult:
    """Crea lo que falte. No hace commit: lo decide quien llama."""
    result = SeedResult()
    _seed_categories(db, data, result)
    _seed_products(db, data, result)
    _seed_settings(db, data, result)
    _seed_admin(db, admin_email, admin_password, result)
    return result


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    settings = get_settings()
    with SessionLocal() as db, db.begin():
        result = run_seed(db, load_data(), settings.seed_admin_email, settings.seed_admin_password)
    logger.info(
        "Seed OK: %s categorías, %s productos, %s settings nuevos; admin %s",
        result.categories,
        result.products,
        result.settings,
        "creado" if result.admin_created else "sin cambios",
    )


if __name__ == "__main__":
    main()
