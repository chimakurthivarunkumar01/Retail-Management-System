from fastapi import APIRouter, Depends

from app.api.deps import get_auth_service, get_current_user, require_permissions
from app.repositories.auth_repository import UserRecord
from app.schemas.auth import ShopProfileResponse, ShopUpdateRequest
from app.services.auth_service import AuthService

router = APIRouter()


@router.get("/current", response_model=ShopProfileResponse)
def get_current_shop(
    current_user: UserRecord = Depends(get_current_user),
    service: AuthService = Depends(get_auth_service),
) -> ShopProfileResponse:
    return service.get_current_shop(current_user)


@router.patch("/current", response_model=ShopProfileResponse)
def update_current_shop(
    payload: ShopUpdateRequest,
    current_user: UserRecord = Depends(require_permissions("shop:manage")),
    service: AuthService = Depends(get_auth_service),
) -> ShopProfileResponse:
    return service.update_current_shop(current_user, payload)
