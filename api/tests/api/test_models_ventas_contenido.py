"""Restricciones de la base para precios, carrito, pedidos, pagos, comprobantes y contenido."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import (
    AuditLog,
    Cart,
    CartItem,
    Invoice,
    OrderItem,
    Payment,
    Promotion,
    Setting,
    Shipment,
    ShippingRate,
)
from app.models.enums import (
    InvoiceStatus,
    InvoiceType,
    OrderStatus,
    PaymentMethod,
    PaymentStatus,
    PromotionScope,
    PromotionType,
)
from tests.factories import make_order, make_user, make_variant

NOW = datetime(2026, 12, 1, tzinfo=UTC)


def _promotion(db: Session, **kwargs: object) -> Promotion:
    data: dict[str, object] = {
        "name": "Hot Sale",
        "type": PromotionType.PERCENTAGE,
        "value": Decimal("10"),
        "scope": PromotionScope.PRODUCT,
        "target_id": 1,
        "starts_at": NOW,
        "ends_at": NOW + timedelta(days=7),
    }
    promotion = Promotion(**(data | kwargs))
    db.add(promotion)
    db.flush()
    return promotion


def test_oferta_valida(db: Session) -> None:
    assert _promotion(db).is_active is True


@pytest.mark.parametrize(
    ("kwargs", "constraint"),
    [
        ({"value": Decimal("0")}, "ck_promotions_value_positive"),
        ({"value": Decimal("101")}, "ck_promotions_percentage_max_100"),
        ({"ends_at": NOW}, "ck_promotions_valid_period"),
    ],
)
def test_oferta_invalida(db: Session, kwargs: dict[str, object], constraint: str) -> None:
    with pytest.raises(IntegrityError, match=constraint):
        _promotion(db, **kwargs)


def test_monto_fijo_puede_superar_100(db: Session) -> None:
    assert _promotion(db, type=PromotionType.FIXED, value=Decimal("5000")).id


def test_carrito_no_repite_variante(db: Session) -> None:
    variant = make_variant(db)
    cart = Cart(user_id=make_user(db).id)
    cart.items.append(CartItem(variant_id=variant.id, quantity=1))
    db.add(cart)
    db.flush()

    cart.items.append(CartItem(variant_id=variant.id, quantity=2))
    with pytest.raises(IntegrityError, match="uq_cart_items_cart_id_variant_id"):
        db.flush()


def test_pedido_por_defecto_pendiente_de_pago(db: Session) -> None:
    order = make_order(db)
    db.refresh(order)

    assert order.status is OrderStatus.PENDIENTE_PAGO
    assert order.user_id is None  # invitado
    assert order.discount == Decimal("0.00")


def test_item_del_pedido_conserva_la_copia_si_se_borra_la_variante(db: Session) -> None:
    variant = make_variant(db, sku="CCE001")
    order = make_order(db)
    item = OrderItem(
        order_id=order.id,
        variant_id=variant.id,
        product_name="Caballete central",
        sku="CCE001",
        unit_price=Decimal("1000"),
        unit_price_final=Decimal("900"),
        quantity=1,
        subtotal=Decimal("900"),
    )
    db.add(item)
    db.flush()

    db.delete(variant.product)
    db.flush()
    db.refresh(item)

    assert item.variant_id is None
    assert item.sku == "CCE001"


def test_mp_payment_id_unico(db: Session) -> None:
    order = make_order(db)
    for _ in range(2):
        db.add(
            Payment(
                order_id=order.id,
                method=PaymentMethod.MERCADOPAGO,
                amount=order.total,
                mp_payment_id="123456",
            )
        )
    with pytest.raises(IntegrityError, match="uq_payments_mp_payment_id"):
        db.flush()


def test_pago_guarda_notificaciones(db: Session) -> None:
    payment = Payment(
        order_id=make_order(db).id, method=PaymentMethod.TRANSFERENCIA, amount=Decimal("1")
    )
    db.add(payment)
    db.flush()
    db.refresh(payment)

    assert payment.status is PaymentStatus.PENDING
    assert payment.raw_notifications == []


def test_un_envio_por_pedido(db: Session) -> None:
    order = make_order(db)
    db.add_all(
        [Shipment(order_id=order.id, carrier="Andreani", cost=Decimal("0")) for _ in range(2)]
    )
    with pytest.raises(IntegrityError, match="uq_shipments_order_id"):
        db.flush()


def _invoice(order_id: int, number: int, status: InvoiceStatus) -> Invoice:
    return Invoice(
        order_id=order_id,
        type=InvoiceType.B,
        status=status,
        point_of_sale=1,
        number=number,
        total=Decimal("1000"),
    )


def test_no_se_factura_dos_veces_un_pedido(db: Session) -> None:
    order = make_order(db)
    db.add(_invoice(order.id, 1, InvoiceStatus.RECHAZADA))
    db.add(_invoice(order.id, 2, InvoiceStatus.EMITIDA))
    db.flush()  # el rechazo no cuenta

    db.add(_invoice(order.id, 3, InvoiceStatus.EMITIDA))
    with pytest.raises(IntegrityError, match="uq_invoices_order_id_fiscal"):
        db.flush()


def test_numeracion_fiscal_unica(db: Session) -> None:
    db.add(_invoice(make_order(db).id, 7, InvoiceStatus.EMITIDA))
    db.add(_invoice(make_order(db).id, 7, InvoiceStatus.EMITIDA))
    with pytest.raises(IntegrityError, match="uq_invoices_type_point_of_sale_number"):
        db.flush()


@pytest.mark.parametrize(
    ("cp_from", "cp_to", "constraint"),
    [(999, 2000, "postal_code_range"), (3000, 2000, "postal_code_order")],
)
def test_tarifa_con_rango_de_cp_invalido(
    db: Session, cp_from: int, cp_to: int, constraint: str
) -> None:
    db.add(
        ShippingRate(
            zone="Centro", postal_code_from=cp_from, postal_code_to=cp_to, price=Decimal("1")
        )
    )
    with pytest.raises(IntegrityError, match=constraint):
        db.flush()


def test_setting_guarda_json_y_clave_unica(db: Session) -> None:
    db.add(Setting(key="whatsapp", value={"number": "+5493492608593"}))
    db.flush()

    db.add(Setting(key="whatsapp", value={}))
    with pytest.raises(IntegrityError, match="uq_settings_key"):
        db.flush()


def test_audit_log_sin_usuario_para_acciones_del_sistema(db: Session) -> None:
    entry = AuditLog(action="order.expire", entity="order", entity_id=1, detail={"motivo": "x"})
    db.add(entry)
    db.flush()
    db.refresh(entry)

    assert entry.user_id is None
    assert entry.created_at is not None
