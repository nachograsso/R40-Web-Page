"""Dependencias de FastAPI reutilizables: sesión del usuario y roles."""

from dataclasses import dataclass
from typing import Annotated

from fastapi import Cookie, Depends, Query
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.core.errors import PermissionDeniedError, UnauthorizedError
from app.core.security import AUTH_COOKIE, InvalidTokenError, decode_token
from app.models import User
from app.models.audit import set_audit_user
from app.models.enums import UserRole

DbSession = Annotated[Session, Depends(get_db)]
AppSettings = Annotated[Settings, Depends(get_settings)]
SessionCookie = Annotated[str | None, Cookie(alias=AUTH_COOKIE, include_in_schema=False)]


def get_optional_user(
    db: DbSession, settings: AppSettings, token: SessionCookie = None
) -> User | None:
    """Usuario logueado, o None si no hay sesión válida (rutas públicas)."""
    if not token:
        return None
    try:
        user_id = decode_token(token, settings)
    except InvalidTokenError:
        return None
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        return None
    set_audit_user(db, user.id)
    return user


def get_current_user(db: DbSession, settings: AppSettings, token: SessionCookie = None) -> User:
    if not token:
        raise UnauthorizedError("Iniciá sesión para continuar")
    try:
        user_id = decode_token(token, settings)
    except InvalidTokenError as exc:
        raise UnauthorizedError("La sesión venció o no es válida") from exc
    user = db.get(User, user_id)
    if user is None:
        raise UnauthorizedError("La sesión venció o no es válida")
    if not user.is_active:
        raise PermissionDeniedError("Usuario desactivado", code="user_inactive")
    set_audit_user(db, user.id)
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
OptionalUser = Annotated[User | None, Depends(get_optional_user)]


def require_admin(user: CurrentUser) -> User:
    if user.role is not UserRole.ADMIN:
        raise PermissionDeniedError("Acceso solo para administradores")
    return user


AdminUser = Annotated[User, Depends(require_admin)]


@dataclass(frozen=True)
class PageParams:
    page: int
    size: int

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.size


def pagination(
    page: Annotated[int, Query(ge=1, description="Página (desde 1)")] = 1,
    size: Annotated[int, Query(ge=1, le=100, description="Ítems por página")] = 20,
) -> PageParams:
    return PageParams(page=page, size=size)


Pagination = Annotated[PageParams, Depends(pagination)]
