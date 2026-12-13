import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import status

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.core.security import (
    ROLE_PERMISSIONS,
    create_access_token,
    generate_opaque_token,
    hash_opaque_token,
    hash_password,
    verify_password,
)
from app.repositories.auth_repository import AuditLogRecord, AuthRepository, ShopRecord, UserRecord
from app.schemas.auth import (
    ChangePasswordRequest,
    CreateStaffUserRequest,
    LoginRequest,
    MessageResponse,
    RegisterOwnerRequest,
    SessionResponse,
    ShopProfileResponse,
    ShopUpdateRequest,
    TokenPairResponse,
    UpdateProfileRequest,
    UpdateStaffUserRequest,
    UserProfileResponse,
)
from app.utils.notification_dispatcher import send_email_notification


class AuthService:
    def __init__(self, repo: AuthRepository) -> None:
        self.repo = repo
        self.settings = get_settings()

    def _audit(
        self,
        *,
        shop_id: Optional[str],
        actor_user_id: Optional[str],
        action: str,
        resource_type: str,
        resource_id: Optional[str] = None,
        after_json: Optional[dict] = None,
    ) -> None:
        try:
            self.repo.add_audit_log(
                AuditLogRecord(
                    id=str(uuid.uuid4()),
                    shop_id=shop_id,
                    actor_user_id=actor_user_id,
                    action=action,
                    resource_type=resource_type,
                    resource_id=resource_id,
                    after_json=after_json,
                )
            )
        except Exception:
            pass

    def build_user_profile(self, user: UserRecord) -> UserProfileResponse:
        perms = sorted(ROLE_PERMISSIONS.get(user.role_name, frozenset()))
        return UserProfileResponse(
            id=user.id,
            full_name=user.full_name,
            email=user.email,
            phone=user.phone,
            role=user.role_name,
            permissions=perms,
            shop_id=user.shop_id,
            shop_name=user.shop_name,
            branch_id=user.branch_id,
            is_active=user.is_active,
            created_at=user.created_at,
        )

    def _to_shop_profile(self, s: ShopRecord) -> ShopProfileResponse:
        return ShopProfileResponse(
            id=s.id,
            name=s.name,
            slug=s.slug,
            business_type=s.business_type,
            currency=s.currency,
            timezone=s.timezone,
            phone=s.phone,
            email=s.email,
            address=s.address,
            is_active=s.is_active,
            created_at=s.created_at,
        )

    def _issue_token_pair(self, user: UserRecord) -> TokenPairResponse:
        access_token = create_access_token(
            subject=user.id,
            role=user.role_name,
            shop_id=user.shop_id,
            branch_id=user.branch_id,
        )
        raw_refresh = generate_opaque_token()
        expires_at = datetime.now(timezone.utc) + timedelta(
            days=self.settings.refresh_token_expire_days
        )
        self.repo.save_refresh_token(user.id, hash_opaque_token(raw_refresh), expires_at)
        return TokenPairResponse(
            access_token=access_token,
            refresh_token=raw_refresh,
            user=self.build_user_profile(user),
        )

    def register_owner(self, payload: RegisterOwnerRequest) -> TokenPairResponse:
        existing = self.repo.get_user_by_email(payload.email)
        if existing is not None:
            raise AppException(
                "An account with this email already exists.",
                status_code=status.HTTP_409_CONFLICT,
                error_code="EMAIL_ALREADY_REGISTERED",
            )

        user = self.repo.create_owner_with_shop(
            full_name=payload.full_name,
            email=payload.email,
            password_hash=hash_password(payload.password),
            phone=payload.phone,
            shop_name=payload.shop_name,
            business_type=payload.business_type,
            branch_name=payload.branch_name,
        )
        self._audit(
            shop_id=user.shop_id,
            actor_user_id=user.id,
            action="owner_registered",
            resource_type="shop",
            resource_id=user.shop_id,
            after_json={"shop_name": payload.shop_name, "email": user.email},
        )
        return self._issue_token_pair(user)

    def login(self, payload: LoginRequest) -> TokenPairResponse:
        user = self.repo.get_user_by_email(payload.email)
        if user is None or not verify_password(payload.password, user.password_hash):
            raise AppException(
                "Invalid email or password.",
                status_code=status.HTTP_401_UNAUTHORIZED,
                error_code="INVALID_CREDENTIALS",
            )
        if not user.is_active:
            raise AppException(
                "User account is deactivated.",
                status_code=status.HTTP_403_FORBIDDEN,
                error_code="ACCOUNT_INACTIVE",
            )
        if user.shop_id:
            shop = self.repo.get_shop(user.shop_id)
            if shop is not None and not shop.is_active:
                raise AppException(
                    "This shop account has been suspended by platform administration.",
                    status_code=status.HTTP_403_FORBIDDEN,
                    error_code="SHOP_SUSPENDED",
                )
        self.repo.update_last_login(user.id)
        self._audit(
            shop_id=user.shop_id,
            actor_user_id=user.id,
            action="user_login",
            resource_type="user",
            resource_id=user.id,
        )
        return self._issue_token_pair(user)

    def refresh_session(self, raw_refresh_token: str) -> TokenPairResponse:
        token_hash = hash_opaque_token(raw_refresh_token)
        stored = self.repo.get_refresh_token(token_hash)
        now = datetime.now(timezone.utc)
        expires_at = stored.expires_at if stored else now
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if stored is None or stored.revoked_at is not None or expires_at <= now:
            raise AppException(
                "Refresh token is invalid or expired.",
                status_code=status.HTTP_401_UNAUTHORIZED,
                error_code="INVALID_REFRESH_TOKEN",
            )

        user = self.repo.get_user_by_id(stored.user_id)
        if user is None or not user.is_active:
            raise AppException(
                "Account is unavailable.",
                status_code=status.HTTP_401_UNAUTHORIZED,
                error_code="ACCOUNT_UNAVAILABLE",
            )

        self.repo.revoke_refresh_token(token_hash)
        return self._issue_token_pair(user)

    def logout(self, raw_refresh_token: str) -> MessageResponse:
        self.repo.revoke_refresh_token(hash_opaque_token(raw_refresh_token))
        return MessageResponse(message="Logged out successfully.")

    def request_password_reset(self, email: str) -> MessageResponse:
        user = self.repo.get_user_by_email(email)
        dev_token: Optional[str] = None
        if user is not None and user.is_active:
            raw_token = generate_opaque_token()
            expires_at = datetime.now(timezone.utc) + timedelta(minutes=30)
            self.repo.save_password_reset_token(user.id, hash_opaque_token(raw_token), expires_at)
            send_email_notification(
                user.email,
                "SmartRetail Password Reset",
                f"Use this one-time reset token within 30 minutes to reset your SmartRetail password:\n\n{raw_token}",
            )
            if self.settings.debug and self.settings.app_env != "production":
                dev_token = raw_token

        return MessageResponse(
            message="If an account matches that email, password reset instructions have been issued.",
            dev_reset_token=dev_token,
        )

    def reset_password(self, raw_reset_token: str, new_password: str) -> MessageResponse:
        token_hash = hash_opaque_token(raw_reset_token)
        stored = self.repo.get_password_reset_token(token_hash)
        now = datetime.now(timezone.utc)
        expires_at = stored.expires_at if stored else now
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if stored is None or stored.used_at is not None or expires_at <= now:
            raise AppException(
                "Password reset token is invalid or expired.",
                status_code=status.HTTP_400_BAD_REQUEST,
                error_code="INVALID_RESET_TOKEN",
            )

        self.repo.update_user_password(stored.user_id, hash_password(new_password))
        self.repo.mark_password_reset_used(token_hash)
        self.repo.revoke_all_user_refresh_tokens(stored.user_id)
        return MessageResponse(message="Password has been reset successfully.")

    def update_profile(self, actor: UserRecord, payload: UpdateProfileRequest) -> UserProfileResponse:
        updated = self.repo.update_user_profile(actor.id, payload.full_name, payload.phone)
        if not updated:
            raise AppException("User not found.", status_code=status.HTTP_404_NOT_FOUND)
        return self.build_user_profile(updated)

    def change_password(self, actor: UserRecord, payload: ChangePasswordRequest) -> MessageResponse:
        user = self.repo.get_user_by_id(actor.id)
        if not user or not verify_password(payload.current_password, user.password_hash):
            raise AppException(
                "Current password is incorrect.",
                status_code=status.HTTP_400_BAD_REQUEST,
                error_code="INVALID_PASSWORD",
            )
        self.repo.update_user_password(actor.id, hash_password(payload.new_password))
        self.repo.revoke_all_user_refresh_tokens(actor.id)
        self._audit(
            shop_id=actor.shop_id,
            actor_user_id=actor.id,
            action="password_changed",
            resource_type="user",
            resource_id=actor.id,
        )
        return MessageResponse(message="Password updated successfully. Please sign in again on other devices.")

    def list_sessions(self, actor: UserRecord) -> List[SessionResponse]:
        now = datetime.now(timezone.utc)
        rows = self.repo.list_user_sessions(actor.id)
        results: List[SessionResponse] = []
        for r in rows:
            exp = r.expires_at if r.expires_at.tzinfo else r.expires_at.replace(tzinfo=timezone.utc)
            results.append(
                SessionResponse(
                    id=r.id,
                    expires_at=r.expires_at,
                    revoked_at=r.revoked_at,
                    is_active=r.revoked_at is None and exp > now,
                )
            )
        return results

    def revoke_session(self, actor: UserRecord, session_id: str) -> MessageResponse:
        ok = self.repo.revoke_session_by_id(actor.id, session_id)
        if not ok:
            raise AppException("Active session not found.", status_code=status.HTTP_404_NOT_FOUND)
        return MessageResponse(message="Session revoked.")

    def create_staff_user(
        self, actor: UserRecord, payload: CreateStaffUserRequest
    ) -> UserProfileResponse:
        if not actor.shop_id:
            raise AppException(
                "Actor is not associated with a shop.",
                status_code=status.HTTP_403_FORBIDDEN,
                error_code="SHOP_CONTEXT_REQUIRED",
            )
        if self.repo.get_user_by_email(payload.email) is not None:
            raise AppException(
                "A user with this email already exists.",
                status_code=status.HTTP_409_CONFLICT,
                error_code="EMAIL_ALREADY_REGISTERED",
            )

        staff = self.repo.create_staff_user(
            shop_id=actor.shop_id,
            branch_id=payload.branch_id or actor.branch_id,
            role_name=payload.role_name,
            full_name=payload.full_name,
            email=payload.email,
            password_hash=hash_password(payload.password),
            phone=payload.phone,
        )
        self._audit(
            shop_id=actor.shop_id,
            actor_user_id=actor.id,
            action="staff_created",
            resource_type="user",
            resource_id=staff.id,
            after_json={"email": staff.email, "role": staff.role_name},
        )
        return self.build_user_profile(staff)

    def list_shop_users(self, actor: UserRecord) -> List[UserProfileResponse]:
        if not actor.shop_id:
            raise AppException(
                "Shop context required to list staff.",
                status_code=status.HTTP_403_FORBIDDEN,
                error_code="SHOP_CONTEXT_REQUIRED",
            )
        users = self.repo.list_users_by_shop(actor.shop_id)
        return [self.build_user_profile(u) for u in users]

    def update_staff_user(
        self, actor: UserRecord, user_id: str, payload: UpdateStaffUserRequest
    ) -> UserProfileResponse:
        if not actor.shop_id:
            raise AppException("Shop context required.", status_code=status.HTTP_403_FORBIDDEN)
        if user_id == actor.id and payload.is_active is False:
            raise AppException("You cannot deactivate your own account.", status_code=status.HTTP_400_BAD_REQUEST)
        updated = self.repo.update_staff_user(
            actor.shop_id,
            user_id,
            full_name=payload.full_name,
            phone=payload.phone,
            role_name=payload.role_name,
            branch_id=payload.branch_id,
            is_active=payload.is_active,
        )
        if not updated:
            raise AppException("Staff member not found.", status_code=status.HTTP_404_NOT_FOUND)
        if payload.is_active is False:
            self.repo.revoke_all_user_refresh_tokens(updated.id)
        self._audit(
            shop_id=actor.shop_id,
            actor_user_id=actor.id,
            action="staff_updated",
            resource_type="user",
            resource_id=updated.id,
            after_json={"role": updated.role_name, "is_active": updated.is_active},
        )
        return self.build_user_profile(updated)

    def get_current_shop(self, actor: UserRecord) -> ShopProfileResponse:
        if not actor.shop_id:
            raise AppException("Shop context required.", status_code=status.HTTP_403_FORBIDDEN)
        shop = self.repo.get_shop(actor.shop_id)
        if not shop:
            raise AppException("Shop not found.", status_code=status.HTTP_404_NOT_FOUND)
        return self._to_shop_profile(shop)

    def update_current_shop(self, actor: UserRecord, payload: ShopUpdateRequest) -> ShopProfileResponse:
        if not actor.shop_id:
            raise AppException("Shop context required.", status_code=status.HTTP_403_FORBIDDEN)
        updates = payload.model_dump(exclude_unset=True) if hasattr(payload, "model_dump") else payload.dict(exclude_unset=True)
        updated = self.repo.update_shop(actor.shop_id, updates)
        if not updated:
            raise AppException("Shop not found.", status_code=status.HTTP_404_NOT_FOUND)
        self._audit(
            shop_id=actor.shop_id,
            actor_user_id=actor.id,
            action="shop_updated",
            resource_type="shop",
            resource_id=actor.shop_id,
            after_json=updates,
        )
        return self._to_shop_profile(updated)
