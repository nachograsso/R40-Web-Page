"""Gestión de usuarios desde el panel de administración."""

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.deps import PageParams
from app.core.errors import ConflictError, NotFoundError
from app.models import User
from app.models.enums import UserRole
from app.schemas.user import AdminUserCreateIn, AdminUserUpdateIn
from app.services import auth as auth_service
from app.services.pagination import LIKE_ESCAPE, contains_pattern, paginate


def create_user(db: Session, data: AdminUserCreateIn) -> User:
    return auth_service.register(db, data, role=data.role)


def list_users(
    db: Session, params: PageParams, role: UserRole | None = None, q: str | None = None
) -> tuple[list[User], int]:
    stmt = select(User).order_by(User.id.desc())
    if role is not None:
        stmt = stmt.where(User.role == role)
    if q:
        pattern = contains_pattern(q)
        stmt = stmt.where(
            or_(
                User.email.ilike(pattern, escape=LIKE_ESCAPE),
                User.first_name.ilike(pattern, escape=LIKE_ESCAPE),
                User.last_name.ilike(pattern, escape=LIKE_ESCAPE),
            )
        )
    return paginate(db, stmt, params)


def update_user(db: Session, admin: User, user_id: int, data: AdminUserUpdateIn) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise NotFoundError("Usuario inexistente")
    if data.is_active is False and user.id == admin.id:
        # Evita que el panel quede sin ningún admin con acceso.
        raise ConflictError("No podés desactivar tu propio usuario", code="self_deactivation")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    db.commit()
    return user
