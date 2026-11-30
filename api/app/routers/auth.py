"""Registro, inicio y cierre de sesión."""

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Request, Response, status

from app.core.deps import AppSettings, CurrentUser, DbSession
from app.core.errors import PermissionDeniedError, UnauthorizedError
from app.core.rate_limit import LoginRateLimiter, get_login_limiter, login_key
from app.core.security import clear_auth_cookie, create_access_token, set_auth_cookie
from app.integrations.email import EmailSender, get_email_sender
from app.models import User
from app.models.enums import UserRole
from app.schemas.auth import (
    ForgotPasswordIn,
    LoginIn,
    MessageOut,
    RegisterIn,
    ResetPasswordIn,
    UserOut,
)
from app.services import auth as auth_service
from app.services import password_reset

router = APIRouter(tags=["auth"])

Limiter = Annotated[LoginRateLimiter, Depends(get_login_limiter)]
Mailer = Annotated[EmailSender, Depends(get_email_sender)]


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


@router.post("/auth/forgot-password")
def forgot_password(
    data: ForgotPasswordIn,
    background: BackgroundTasks,
    db: DbSession,
    settings: AppSettings,
    mailer: Mailer,
) -> MessageOut:
    """Siempre responde lo mismo, para no revelar qué emails tienen cuenta."""
    result = password_reset.request_reset(db, data.email, settings)
    if result is not None:
        user, token = result
        background.add_task(
            password_reset.send_reset_email, mailer, user.email, user.first_name, token, settings
        )
    return MessageOut(
        message="Si el email está registrado, te enviamos un link para cambiar la contraseña."
    )


@router.post("/auth/reset-password")
def reset_password(data: ResetPasswordIn, db: DbSession) -> MessageOut:
    password_reset.reset_password(db, data.token, data.password)
    return MessageOut(message="Listo, ya podés iniciar sesión con tu nueva contraseña.")
