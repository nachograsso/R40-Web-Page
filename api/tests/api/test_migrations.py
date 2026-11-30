"""Las migraciones reflejan exactamente los modelos y se pueden revertir."""

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import Engine, inspect

from app.models import Base


def test_modelos_y_migraciones_sincronizados(engine: Engine) -> None:
    with engine.connect() as connection:
        context = MigrationContext.configure(connection, opts={"compare_type": True})
        diff = compare_metadata(context, Base.metadata)

    assert diff == [], "Hay cambios en los modelos sin migración: correr alembic revision"


def test_downgrade_y_upgrade_completos(engine: Engine, alembic_config: Config) -> None:
    expected = set(Base.metadata.tables)

    command.downgrade(alembic_config, "base")
    assert set(inspect(engine).get_table_names()) == {"alembic_version"}

    command.upgrade(alembic_config, "head")
    assert expected <= set(inspect(engine).get_table_names())


def test_estan_todas_las_tablas_del_modelo(engine: Engine) -> None:
    expected = {
        "users", "addresses", "categories", "products", "product_variants",
        "product_images", "promotions", "price_history", "carts", "cart_items",
        "orders", "order_items", "payments", "shipments", "invoices",
        "shipping_rates", "faq_items", "settings", "audit_log", "password_reset_tokens",
    }  # fmt: skip

    assert set(inspect(engine).get_table_names()) - {"alembic_version"} == expected
