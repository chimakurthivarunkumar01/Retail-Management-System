from typing import List
from fastapi import APIRouter, Depends, status

from app.api.deps import get_auth_service, get_current_user
from app.repositories.auth_repository import UserRecord
from app.schemas.auth import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    RefreshTokenRequest,
    RegisterOwnerRequest,
    ResetPasswordRequest,
    SessionResponse,
    TokenPairResponse,
    UpdateProfileRequest,
    UserProfileResponse,
)
from app.services.auth_service import AuthService

router = APIRouter()


@router.post("/register", response_model=TokenPairResponse, status_code=status.HTTP_201_CREATED)
def register_owner(
    payload: RegisterOwnerRequest,
    service: AuthService = Depends(get_auth_service),
) -> TokenPairResponse:
    return service.register_owner(payload)


@router.post("/login", response_model=TokenPairResponse)
def login(
    payload: LoginRequest,
    service: AuthService = Depends(get_auth_service),
) -> TokenPairResponse:
    return service.login(payload)


@router.post("/refresh", response_model=TokenPairResponse)
def refresh_token(
    payload: RefreshTokenRequest,
    service: AuthService = Depends(get_auth_service),
) -> TokenPairResponse:
    return service.refresh_session(payload.refresh_token)


@router.post("/logout", response_model=MessageResponse)
def logout(
    payload: RefreshTokenRequest,
    service: AuthService = Depends(get_auth_service),
) -> MessageResponse:
    return service.logout(payload.refresh_token)


@router.post("/forgot-password", response_model=MessageResponse)
def forgot_password(
    payload: ForgotPasswordRequest,
    service: AuthService = Depends(get_auth_service),
) -> MessageResponse:
    return service.request_password_reset(payload.email)


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(
    payload: ResetPasswordRequest,
    service: AuthService = Depends(get_auth_service),
) -> MessageResponse:
    return service.reset_password(payload.reset_token, payload.new_password)


@router.get("/me", response_model=UserProfileResponse)
def get_me(
    current_user: UserRecord = Depends(get_current_user),
    service: AuthService = Depends(get_auth_service),
) -> UserProfileResponse:
    return service.build_user_profile(current_user)


@router.patch("/me", response_model=UserProfileResponse)
def update_me(
    payload: UpdateProfileRequest,
    current_user: UserRecord = Depends(get_current_user),
    service: AuthService = Depends(get_auth_service),
) -> UserProfileResponse:
    return service.update_profile(current_user, payload)


@router.post("/change-password", response_model=MessageResponse)
def change_password(
    payload: ChangePasswordRequest,
    current_user: UserRecord = Depends(get_current_user),
    service: AuthService = Depends(get_auth_service),
) -> MessageResponse:
    return service.change_password(current_user, payload)


@router.get("/sessions", response_model=List[SessionResponse])
def list_sessions(
    current_user: UserRecord = Depends(get_current_user),
    service: AuthService = Depends(get_auth_service),
) -> List[SessionResponse]:
    return service.list_sessions(current_user)


@router.delete("/sessions/{session_id}", response_model=MessageResponse)
def revoke_session(
    session_id: str,
    current_user: UserRecord = Depends(get_current_user),
    service: AuthService = Depends(get_auth_service),
) -> MessageResponse:
    return service.revoke_session(current_user, session_id)
