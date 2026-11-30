"""Restricciones de la base para usuarios y catálogo (contra Postgres real)."""

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError, StatementError
from sqlalchemy.orm import Session

from app.models import Category, ProductVariant
from app.models.audit import set_audit_user
from app.models.enums import CategoryStatus, CondicionIva, UserRole
from tests.factories import (
    make_address,
    make_category,
    make_product,
    make_user,
    make_variant,
)


def test_valores_por_defecto_del_usuario(db: Session) -> None:
    user = make_user(db)
    db.refresh(user)

    assert user.role is UserRole.CLIENTE
    assert user.condicion_iva is CondicionIva.CONSUMIDOR_FINAL
    assert user.is_active is True
    assert user.created_at is not None


def test_email_duplicado(db: Session) -> None:
    make_user(db, email="repetido@test.com")
    with pytest.raises(IntegrityError, match="uq_users_email"):
        make_user(db, email="repetido@test.com")


def test_una_sola_direccion_por_defecto_por_usuario(db: Session) -> None:
    user = make_user(db)
    make_address(db, user=user, is_default=True)
    make_address(db, user=user, is_default=False)
    make_address(db, is_default=True)  # otro usuario: permitido

    with pytest.raises(IntegrityError, match="uq_addresses_user_id_default"):
        make_address(db, user=user, is_default=True)


def test_catalogo_completo_con_relaciones(db: Session) -> None:
    category = make_category(db, name="Caballetes centrales")
    product = make_product(db, category=category)
    make_variant(db, product=product, sku="CCE001", price="363700.00")
    db.expire_all()

    loaded = db.scalars(select(Category).where(Category.id == category.id)).one()
    assert loaded.products[0].variants[0].sku == "CCE001"
    assert str(loaded.products[0].variants[0].price) == "363700.00"


def test_auditoria_completa_el_usuario_que_crea(db: Session) -> None:
    admin = make_user(db, role=UserRole.ADMIN)
    set_audit_user(db, admin.id)

    product = make_product(db)

    assert product.created_by == admin.id
    assert product.updated_by == admin.id


def test_sku_duplicado(db: Session) -> None:
    make_variant(db, sku="CCE001")
    with pytest.raises(IntegrityError, match="uq_product_variants_sku"):
        make_variant(db, sku="CCE001")


@pytest.mark.parametrize("price", ["0", "-1.00"])
def test_precio_debe_ser_positivo(db: Session, price: str) -> None:
    with pytest.raises(IntegrityError, match="ck_product_variants_price_positive"):
        make_variant(db, price=price)


def test_stock_no_puede_ser_negativo(db: Session) -> None:
    with pytest.raises(IntegrityError, match="ck_product_variants_stock_non_negative"):
        make_variant(db, stock=-1)


def test_estado_invalido_rechazado_por_la_base(db: Session) -> None:
    with pytest.raises(IntegrityError, match="ck_categories_status"):
        db.execute(text("INSERT INTO categories (name, slug, status) VALUES ('X', 'x', 'borrada')"))


def test_estado_invalido_rechazado_por_el_orm(db: Session) -> None:
    db.add(Category(name="X", slug="x", status="borrada"))
    with pytest.raises(StatementError):
        db.flush()


def test_no_se_borra_una_categoria_con_productos(db: Session) -> None:
    product = make_product(db)
    with pytest.raises(IntegrityError, match="fk_products_category_id_categories"):
        db.execute(text("DELETE FROM categories WHERE id = :id"), {"id": product.category_id})


def test_borrar_un_producto_borra_sus_variantes(db: Session) -> None:
    variant = make_variant(db)
    db.delete(variant.product)
    db.flush()

    assert db.get(ProductVariant, variant.id) is None


def test_categoria_proximamente(db: Session) -> None:
    category = make_category(db, status=CategoryStatus.PROXIMAMENTE)
    db.expire_all()

    assert db.get(Category, category.id).status is CategoryStatus.PROXIMAMENTE
