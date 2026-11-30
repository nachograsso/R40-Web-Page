"""Perfil del usuario y sus direcciones de envío."""

from typing import Any

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.models import Address, User
from app.schemas.user import AddressIn, AddressUpdateIn, ProfileUpdateIn


def update_profile(db: Session, user: User, data: ProfileUpdateIn) -> User:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    db.commit()
    return user


def list_addresses(db: Session, user: User) -> list[Address]:
    return list(
        db.scalars(
            select(Address)
            .where(Address.user_id == user.id)
            .order_by(Address.is_default.desc(), Address.id)
        )
    )


def _get_own_address(db: Session, user: User, address_id: int) -> Address:
    address = db.get(Address, address_id)
    # La dirección de otro usuario responde igual que una inexistente.
    if address is None or address.user_id != user.id:
        raise NotFoundError("Dirección inexistente")
    return address


def _clear_default(db: Session, user: User) -> None:
    """Desmarca la dirección por defecto actual antes de marcar otra (índice único parcial)."""
    db.execute(
        update(Address)
        .where(Address.user_id == user.id, Address.is_default.is_(True))
        .values(is_default=False)
    )


def create_address(db: Session, user: User, data: AddressIn) -> Address:
    values: dict[str, Any] = data.model_dump()
    has_addresses = db.scalar(select(Address.id).where(Address.user_id == user.id).limit(1))
    if has_addresses is None:
        values["is_default"] = True  # la primera dirección queda por defecto
    elif values["is_default"]:
        _clear_default(db, user)
    address = Address(user_id=user.id, **values)
    db.add(address)
    db.commit()
    return address


def update_address(db: Session, user: User, address_id: int, data: AddressUpdateIn) -> Address:
    address = _get_own_address(db, user, address_id)
    values = data.model_dump(exclude_unset=True)
    if values.get("is_default") and not address.is_default:
        _clear_default(db, user)
    for field, value in values.items():
        setattr(address, field, value)
    db.commit()
    return address


def delete_address(db: Session, user: User, address_id: int) -> None:
    address = _get_own_address(db, user, address_id)
    was_default = address.is_default
    db.delete(address)
    db.flush()
    if was_default:
        # Pasa a ser la de por defecto la dirección más reciente que quede.
        replacement = db.scalars(
            select(Address).where(Address.user_id == user.id).order_by(Address.id.desc()).limit(1)
        ).first()
        if replacement is not None:
            replacement.is_default = True
    db.commit()
