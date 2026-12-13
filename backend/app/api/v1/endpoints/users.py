from typing import List
from fastapi import APIRouter, Depends, status

from app.api.deps import get_auth_service, require_permissions
from app.repositories.auth_repository import UserRecord
from app.schemas.auth import CreateStaffUserRequest, UpdateStaffUserRequest, UserProfileResponse
from app.services.auth_service import AuthService

router = APIRouter()


@router.get("", response_model=List[UserProfileResponse])
def list_shop_staff(
    current_user: UserRecord = Depends(require_permissions("users:read")),
    service: AuthService = Depends(get_auth_service),
) -> List[UserProfileResponse]:
    return service.list_shop_users(current_user)


@router.post("", response_model=UserProfileResponse, status_code=status.HTTP_201_CREATED)
def create_shop_staff(
    payload: CreateStaffUserRequest,
    current_user: UserRecord = Depends(require_permissions("users:manage")),
    service: AuthService = Depends(get_auth_service),
) -> UserProfileResponse:
    return service.create_staff_user(current_user, payload)


@router.patch("/{user_id}", response_model=UserProfileResponse)
def update_shop_staff(
    user_id: str,
    payload: UpdateStaffUserRequest,
    current_user: UserRecord = Depends(require_permissions("users:manage")),
    service: AuthService = Depends(get_auth_service),
) -> UserProfileResponse:
    return service.update_staff_user(current_user, user_id, payload)
