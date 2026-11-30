from decimal import Decimal

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import verify_password
from app.models import Category, Product, ProductVariant, Setting, User
from app.models.enums import CategoryStatus, UserRole
from scripts.seed import load_data, run_seed

ADMIN = ("Admin@R40.com.ar", "clave-segura-123")


def _counts(db: Session) -> tuple[int, ...]:
    return tuple(
        db.scalar(select(func.count()).select_from(model))
        for model in (Category, Product, ProductVariant, Setting, User)
    )


def test_carga_el_catalogo_del_sitio_anterior(db: Session) -> None:
    result = run_seed(db, load_data(), *ADMIN)

    assert result.categories == 2
    assert result.products == 16
    variant = db.scalars(select(ProductVariant).where(ProductVariant.sku == "CCE001")).one()
    assert variant.price == Decimal("363700.00")
    assert "Suzuki V-Strom" in variant.product.name
    assert "3.1 kg sin embalaje" in variant.product.description


def test_ropa_y_equipaje_queda_proximamente(db: Session) -> None:
    run_seed(db, load_data())

    category = db.scalars(select(Category).where(Category.slug == "ropa-y-equipaje")).one()
    assert category.status is CategoryStatus.PROXIMAMENTE


def test_crea_el_admin_con_la_contrasena_hasheada(db: Session) -> None:
    assert run_seed(db, load_data(), *ADMIN).admin_created

    admin = db.scalars(select(User).where(User.email == "admin@r40.com.ar")).one()
    assert admin.role is UserRole.ADMIN
    assert verify_password("clave-segura-123", admin.password_hash)


def test_sin_variables_de_admin_no_lo_crea(db: Session) -> None:
    assert not run_seed(db, load_data()).admin_created
    assert db.scalar(select(func.count()).select_from(User)) == 0


def test_es_idempotente(db: Session) -> None:
    run_seed(db, load_data(), *ADMIN)
    before = _counts(db)

    second = run_seed(db, load_data(), *ADMIN)

    assert _counts(db) == before
    assert (second.categories, second.products, second.settings) == (0, 0, 0)
    assert not second.admin_created


def test_no_pisa_datos_editados_por_el_admin(db: Session) -> None:
    run_seed(db, load_data())
    variant = db.scalars(select(ProductVariant).where(ProductVariant.sku == "CCE001")).one()
    variant.price = Decimal("400000.00")
    variant.stock = 7
    db.flush()

    run_seed(db, load_data())
    db.refresh(variant)

    assert (variant.price, variant.stock) == (Decimal("400000.00"), 7)


@pytest.mark.parametrize(
    ("email", "password"),
    [
        ("admin@r40.local", "clave-segura-123"),
        ("no-es-email", "clave-segura-123"),
        ("a@r40.com.ar", "corta"),
    ],
)
def test_admin_con_datos_invalidos_falla_con_mensaje_claro(
    db: Session, email: str, password: str
) -> None:
    with pytest.raises(ValueError, match="SEED_ADMIN_EMAIL o SEED_ADMIN_PASSWORD"):
        run_seed(db, load_data(), email, password)
