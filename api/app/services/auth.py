"""Registro y autenticación de usuarios."""

from functools import cache

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, PermissionDeniedError, UnauthorizedError
from app.core.security import hash_password, verify_password
from app.models import User
from app.models.enums import UserRole
from app.schemas.auth import RegisterIn

INVALID_CREDENTIALS = "Email o contraseña incorrectos"


@cache
def _dummy_hash() -> str:
    return hash_password("contraseña-que-no-existe")


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalars(select(User).where(User.email == email.strip().lower())).one_or_none()


def register(db: Session, data: RegisterIn, role: UserRole = UserRole.CLIENTE) -> User:
    """Registro público (siempre cliente) o alta desde el admin (puede crear admins)."""
    if get_user_by_email(db, data.email) is not None:
        raise ConflictError("Ya existe una cuenta con ese email", code="email_taken")
    user = User(
        email=data.email,
        password_hash=hash_password(data.password),
        first_name=data.first_name,
        last_name=data.last_name,
        phone=data.phone,
        dni_cuit=data.dni_cuit,
        condicion_iva=data.condicion_iva,
        role=role,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:  # registro simultáneo con el mismo email
        db.rollback()
        raise ConflictError("Ya existe una cuenta con ese email", code="email_taken") from exc
    return user


def authenticate(db: Session, email: str, password: str) -> User:
    """Devuelve el usuario si email y contraseña son correctos.

    El mensaje de error es el mismo exista o no el email, y si no existe igual se
    verifica contra un hash fijo para que el tiempo de respuesta no lo delate.
    El aviso de usuario desactivado solo se da con la contraseña correcta.
    """
    user = get_user_by_email(db, email)
    if user is None:
        verify_password(password, _dummy_hash())
        raise UnauthorizedError(INVALID_CREDENTIALS, code="invalid_credentials")
    if not verify_password(password, user.password_hash):
        raise UnauthorizedError(INVALID_CREDENTIALS, code="invalid_credentials")
    if not user.is_active:
        raise PermissionDeniedError("Usuario desactivado", code="user_inactive")
    return user
