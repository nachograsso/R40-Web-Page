"""Panel admin: alta, listado y activación de usuarios."""

from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.deps import AdminUser, DbSession, Pagination
from app.models.enums import UserRole
from app.schemas.auth import UserOut
from app.schemas.common import Page
from app.schemas.user import AdminUserCreateIn, AdminUserUpdateIn
from app.services import admin_users

router = APIRouter(prefix="/admin/users", tags=["admin · usuarios"])


@router.post("", status_code=status.HTTP_201_CREATED)
def create_user(data: AdminUserCreateIn, _: AdminUser, db: DbSession) -> UserOut:
    """Solo un administrador puede crear otros administradores."""
    return UserOut.model_validate(admin_users.create_user(db, data))


@router.get("")
def list_users(
    _: AdminUser,
    db: DbSession,
    params: Pagination,
    role: UserRole | None = None,
    q: Annotated[str | None, Query(max_length=100, description="Email o nombre")] = None,
) -> Page[UserOut]:
    users, total = admin_users.list_users(db, params, role, q)
    return Page[UserOut].build([UserOut.model_validate(u) for u in users], total, params)


@router.patch("/{user_id}")
def update_user(user_id: int, data: AdminUserUpdateIn, admin: AdminUser, db: DbSession) -> UserOut:
    """Activa o desactiva un usuario (uno desactivado no puede iniciar sesión)."""
    return UserOut.model_validate(admin_users.update_user(db, admin, user_id, data))
