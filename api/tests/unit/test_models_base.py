"""Base declarativa, convención de nombres y auditoría (SQLite en memoria)."""

from collections.abc import Iterator

import pytest
from sqlalchemy import BigInteger, ForeignKey, Integer, String, UniqueConstraint, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from app.models import AuditMixin, Base
from app.models.audit import get_audit_user, set_audit_user


class _TestBase(DeclarativeBase):
    metadata = Base.metadata.__class__(naming_convention=Base.metadata.naming_convention)


class _User(_TestBase):
    __tablename__ = "users"

    # Integer (y no BIGINT) para que SQLite lo use como autoincremental.
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(100), unique=True)


class _Thing(AuditMixin, _TestBase):
    __tablename__ = "things"
    __table_args__ = (UniqueConstraint("name", "owner_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(50), index=True)
    owner_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"))


@pytest.fixture
def session() -> Iterator[Session]:
    engine = create_engine("sqlite://")
    _TestBase.metadata.create_all(engine)
    # Igual que SessionLocal: sin expirar al commitear.
    with Session(engine, expire_on_commit=False) as s:
        s.add_all([_User(id=1, email="admin@r40.com.ar"), _User(id=2, email="otro@r40.com.ar")])
        s.commit()
        yield s


def test_convencion_de_nombres_de_constraints() -> None:
    table = _Thing.__table__
    names = {c.name for c in table.constraints} | {i.name for i in table.indexes}

    assert "pk_things" in names
    assert "uq_things_name_owner_id" in names
    assert "fk_things_owner_id_users" in names
    assert "fk_things_created_by_users" in names
    assert "ix_things_name" in names


def test_base_real_usa_la_convencion() -> None:
    assert Base.metadata.naming_convention["pk"] == "pk_%(table_name)s"


def test_sin_usuario_en_la_sesion_quedan_vacios(session: Session) -> None:
    thing = _Thing(name="mate", owner_id=1)
    session.add(thing)
    session.flush()

    assert get_audit_user(session) is None
    assert thing.created_by is None
    assert thing.updated_by is None


def test_al_crear_completa_created_by_y_updated_by(session: Session) -> None:
    set_audit_user(session, 1)
    thing = _Thing(name="mate", owner_id=1)
    session.add(thing)
    session.commit()

    assert thing.created_by == 1
    assert thing.updated_by == 1
    assert thing.created_at is not None


def test_al_modificar_solo_cambia_updated_by(session: Session) -> None:
    set_audit_user(session, 1)
    thing = _Thing(name="mate", owner_id=1)
    session.add(thing)
    session.commit()

    set_audit_user(session, 2)
    thing.name = "termo"
    session.commit()

    assert thing.created_by == 1
    assert thing.updated_by == 2


def test_sin_cambios_reales_no_toca_updated_by(session: Session) -> None:
    set_audit_user(session, 1)
    thing = _Thing(name="mate", owner_id=1)
    session.add(thing)
    session.commit()

    set_audit_user(session, 2)
    thing.name = "mate"  # mismo valor
    session.commit()

    assert thing.updated_by == 1
