"""Perfil del usuario logueado ("Mi cuenta") y sus direcciones."""

from fastapi import APIRouter, Response, status

from app.core.deps import CurrentUser, DbSession
from app.schemas.auth import UserOut
from app.schemas.user import AddressIn, AddressOut, AddressUpdateIn, ProfileUpdateIn
from app.services import users as users_service

router = APIRouter(prefix="/users/me", tags=["usuarios"])


@router.get("")
def get_profile(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)


@router.patch("")
def update_profile(data: ProfileUpdateIn, user: CurrentUser, db: DbSession) -> UserOut:
    return UserOut.model_validate(users_service.update_profile(db, user, data))


@router.get("/addresses")
def list_addresses(user: CurrentUser, db: DbSession) -> list[AddressOut]:
    return [AddressOut.model_validate(a) for a in users_service.list_addresses(db, user)]


@router.post("/addresses", status_code=status.HTTP_201_CREATED)
def create_address(data: AddressIn, user: CurrentUser, db: DbSession) -> AddressOut:
    return AddressOut.model_validate(users_service.create_address(db, user, data))


@router.patch("/addresses/{address_id}")
def update_address(
    address_id: int, data: AddressUpdateIn, user: CurrentUser, db: DbSession
) -> AddressOut:
    return AddressOut.model_validate(users_service.update_address(db, user, address_id, data))


@router.delete("/addresses/{address_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_address(address_id: int, user: CurrentUser, db: DbSession) -> Response:
    users_service.delete_address(db, user, address_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
