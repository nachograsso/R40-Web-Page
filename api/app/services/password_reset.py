"""Recuperación de contraseña con link de un solo uso y vencimiento."""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import DomainError
from app.core.security import hash_password
from app.integrations.email import EmailSender, render
from app.models import User
from app.models.password_reset import PasswordResetToken
from app.services.auth import get_user_by_email


class InvalidResetTokenError(DomainError):
    code = "invalid_reset_token"


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def request_reset(db: Session, email: str, settings: Settings) -> tuple[User, str] | None:
    """Genera un token nuevo (invalida los anteriores). None si no corresponde enviar."""
    user = get_user_by_email(db, email)
    if user is None or not user.is_active:
        return None

    now = datetime.now(UTC)
    db.execute(
        update(PasswordResetToken)
        .where(PasswordResetToken.user_id == user.id, PasswordResetToken.used_at.is_(None))
        .values(used_at=now)
    )
    token = secrets.token_urlsafe(32)
    db.add(
        PasswordResetToken(
            user_id=user.id,
            token_hash=_hash(token),
            expires_at=now + timedelta(minutes=settings.password_reset_minutes),
        )
    )
    db.commit()
    return user, token


def reset_password(db: Session, token: str, new_password: str) -> None:
    record = db.scalars(
        select(PasswordResetToken)
        .where(PasswordResetToken.token_hash == _hash(token))
        .with_for_update()
    ).one_or_none()
    now = datetime.now(UTC)
    user = db.get(User, record.user_id) if record else None
    if (
        record is None
        or record.used_at is not None
        or record.expires_at <= now
        or user is None
        or not user.is_active
    ):
        raise InvalidResetTokenError(
            "El link para cambiar la contraseña no es válido o ya venció. Pedí uno nuevo."
        )

    user.password_hash = hash_password(new_password)
    record.used_at = now
    db.commit()


def send_reset_email(
    sender: EmailSender, to: str, first_name: str, token: str, settings: Settings
) -> None:
    """Recibe valores simples (no el User) porque corre en segundo plano, sin sesión."""
    link = f"{settings.frontend_url}/reset-password?token={token}"
    html_body = render(
        "password_reset",
        name=first_name,
        link=link,
        minutes=settings.password_reset_minutes,
    )
    sender.send(to, "Cambiá tu contraseña de R40", html_body)
