"""Registro, inicio y cierre de sesión."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.deps import AppSettings, CurrentUser, DbSession
from app.core.errors import PermissionDeniedError, UnauthorizedError
from app.core.rate_limit import LoginRateLimiter, get_login_limiter, login_key
from app.core.security import clear_auth_cookie, create_access_token, set_auth_cookie
from app.models import User
from app.models.enums import UserRole
from app.schemas.auth import LoginIn, RegisterIn, UserOut
from app.services import auth as auth_service

router = APIRouter(tags=["auth"])

Limiter = Annotated[LoginRateLimiter, Depends(get_login_limiter)]


def _login(
    request: Request,
    response: Response,
    data: LoginIn,
    db: DbSession,
    settings: AppSettings,
    limiter: LoginRateLimiter,
) -> User:
    key = login_key(request, data.email)
    limiter.check(key)
    try:
        user = auth_service.authenticate(db, data.email, data.password)
    except UnauthorizedError:
        limiter.register_failure(key)
        raise
    limiter.reset(key)
    set_auth_cookie(response, create_access_token(user.id, settings), settings)
    return user


@router.post("/auth/register", status_code=status.HTTP_201_CREATED)
def register(data: RegisterIn, response: Response, db: DbSession, settings: AppSettings) -> UserOut:
    """Crea una cuenta de cliente y deja la sesión iniciada."""
    user = auth_service.register(db, data)
    set_auth_cookie(response, create_access_token(user.id, settings), settings)
    return UserOut.model_validate(user)


@router.post("/auth/login")
def login(
    request: Request,
    response: Response,
    data: LoginIn,
    db: DbSession,
    settings: AppSettings,
    limiter: Limiter,
) -> UserOut:
    return UserOut.model_validate(_login(request, response, data, db, settings, limiter))


@router.post("/admin/auth/login")
def admin_login(
    request: Request,
    response: Response,
    data: LoginIn,
    db: DbSession,
    settings: AppSettings,
    limiter: Limiter,
) -> UserOut:
    """Login del panel (/admin/login del frontend): rechaza a quien no es admin."""
    user = _login(request, response, data, db, settings, limiter)
    if user.role is not UserRole.ADMIN:
        # Al lanzar la excepción la cookie de `response` no se envía.
        raise PermissionDeniedError("Acceso solo para administradores")
    return UserOut.model_validate(user)


@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(settings: AppSettings) -> Response:
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    clear_auth_cookie(response, settings)
    return response


@router.get("/auth/me")
def me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)
