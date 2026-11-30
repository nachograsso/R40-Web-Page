"""Completa `created_by` / `updated_by` con el usuario del request.

El usuario se guarda en `session.info` (y no en un `ContextVar`) porque FastAPI
ejecuta las dependencias sync en un threadpool con una copia del contexto: un
valor seteado ahí no llegaría al endpoint. La sesión, en cambio, es la misma
instancia durante todo el request.
"""

from typing import Any

from sqlalchemy import event
from sqlalchemy.orm import Session

from app.models.base import AuditMixin

AUDIT_USER_KEY = "audit_user_id"


def set_audit_user(session: Session, user_id: int | None) -> None:
    """Indica qué usuario realiza los cambios de esta sesión (None = sistema)."""
    session.info[AUDIT_USER_KEY] = user_id


def get_audit_user(session: Session) -> int | None:
    return session.info.get(AUDIT_USER_KEY)


@event.listens_for(Session, "before_flush")
def _fill_audit_users(session: Session, _flush_context: Any, _instances: Any) -> None:
    user_id = get_audit_user(session)
    if user_id is None:
        return

    for obj in session.new:
        if isinstance(obj, AuditMixin):
            if obj.created_by is None:
                obj.created_by = user_id
            obj.updated_by = user_id

    for obj in session.dirty:
        if isinstance(obj, AuditMixin) and session.is_modified(obj):
            obj.updated_by = user_id
