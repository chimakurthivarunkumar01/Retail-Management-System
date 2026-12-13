from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class RegisterOwnerRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)
    phone: Optional[str] = Field(default=None, max_length=32)
    shop_name: str = Field(..., min_length=2, max_length=160)
    business_type: str = Field(default="grocery", max_length=80)
    branch_name: str = Field(default="Main Store", max_length=140)


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)


class RefreshTokenRequest(BaseModel):
    refresh_token: str = Field(..., min_length=16)


class ForgotPasswordRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)


class ResetPasswordRequest(BaseModel):
    reset_token: str = Field(..., min_length=16)
    new_password: str = Field(..., min_length=8, max_length=128)


class UpdateProfileRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    phone: Optional[str] = Field(default=None, max_length=32)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=8, max_length=128)


class CreateStaffUserRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)
    role_name: str = Field(..., pattern="^(store_manager|inventory_staff|billing_staff)$")
    phone: Optional[str] = Field(default=None, max_length=32)
    branch_id: Optional[str] = None


class UpdateStaffUserRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    phone: Optional[str] = Field(default=None, max_length=32)
    role_name: Optional[str] = Field(default=None, pattern="^(store_manager|inventory_staff|billing_staff)$")
    branch_id: Optional[str] = None
    is_active: Optional[bool] = None


class UserProfileResponse(BaseModel):
    id: str
    full_name: str
    email: str
    phone: Optional[str] = None
    role: str
    permissions: List[str]
    shop_id: Optional[str] = None
    shop_name: Optional[str] = None
    branch_id: Optional[str] = None
    is_active: bool = True
    created_at: datetime


class SessionResponse(BaseModel):
    id: str
    expires_at: datetime
    revoked_at: Optional[datetime] = None
    is_active: bool


class ShopProfileResponse(BaseModel):
    id: str
    name: str
    slug: str
    business_type: str
    currency: str
    timezone: str
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    is_active: bool
    created_at: datetime


class ShopUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=160)
    business_type: Optional[str] = Field(default=None, max_length=80)
    currency: Optional[str] = Field(default=None, max_length=10)
    timezone: Optional[str] = Field(default=None, max_length=64)
    phone: Optional[str] = Field(default=None, max_length=32)
    email: Optional[str] = Field(default=None, max_length=255)
    address: Optional[str] = None


class AuditLogResponse(BaseModel):
    id: str
    shop_id: Optional[str] = None
    actor_user_id: Optional[str] = None
    action: str
    resource_type: str
    resource_id: Optional[str] = None
    before_json: Optional[Dict[str, Any]] = None
    after_json: Optional[Dict[str, Any]] = None
    created_at: datetime


class TokenPairResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserProfileResponse


class MessageResponse(BaseModel):
    message: str
    dev_reset_token: Optional[str] = None
