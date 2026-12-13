import base64
import hashlib
import hmac
import json
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, FrozenSet, Optional

from app.core.config import get_settings

# Canonical 5-role RBAC permission matrix enforced server-side
ROLE_PERMISSIONS: Dict[str, FrozenSet[str]] = {
    "super_admin": frozenset({
        "admin:read",
        "admin:manage_shops",
        "admin:view_audit_logs",
    }),
    "shop_owner": frozenset({
        "shop:manage",
        "branches:manage",
        "users:read",
        "users:manage",
        "products:read",
        "products:write",
        "inventory:read",
        "inventory:write",
        "expiry:manage",
        "purchases:manage",
        "suppliers:manage",
        "billing:operate",
        "sales:read",
        "analytics:read",
        "reports:export",
        "notifications:read",
        "notifications:manage",
    }),
    "store_manager": frozenset({
        "users:read",
        "users:manage",
        "products:read",
        "products:write",
        "inventory:read",
        "inventory:write",
        "expiry:manage",
        "purchases:manage",
        "suppliers:manage",
        "billing:operate",
        "sales:read",
        "analytics:read",
        "reports:export",
        "notifications:read",
        "notifications:manage",
    }),
    "inventory_staff": frozenset({
        "products:read",
        "products:write",
        "inventory:read",
        "inventory:write",
        "expiry:manage",
        "suppliers:read",
        "purchases:receive",
        "notifications:read",
    }),
    "billing_staff": frozenset({
        "products:read",
        "inventory:read",
        "billing:operate",
        "sales:read",
        "notifications:read",
    }),
}

PBKDF2_ITERATIONS = 310_000


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return (
        f"pbkdf2_sha256${PBKDF2_ITERATIONS}$"
        f"{base64.urlsafe_b64encode(salt).decode('ascii')}$"
        f"{base64.urlsafe_b64encode(derived).decode('ascii')}"
    )


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        scheme, iter_str, salt_b64, hash_b64 = stored_hash.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        salt = base64.urlsafe_b64decode(salt_b64.encode("ascii"))
        expected = base64.urlsafe_b64decode(hash_b64.encode("ascii"))
        candidate = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, int(iter_str))
        return hmac.compare_digest(candidate, expected)
    except Exception:
        return False


def hash_opaque_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def generate_opaque_token() -> str:
    return secrets.token_urlsafe(48)


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(segment: str) -> bytes:
    padding = "=" * ((4 - len(segment) % 4) % 4)
    return base64.urlsafe_b64decode((segment + padding).encode("ascii"))


def create_access_token(
    subject: str,
    role: str,
    shop_id: Optional[str],
    branch_id: Optional[str],
    expires_delta: Optional[timedelta] = None,
) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=settings.access_token_expire_minutes))

    header = {"alg": "HS256", "typ": "JWT"}
    payload: Dict[str, Any] = {
        "sub": subject,
        "role": role,
        "shop_id": shop_id,
        "branch_id": branch_id,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }

    header_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    signature = hmac.new(
        settings.jwt_secret_key.encode("utf-8"), signing_input, hashlib.sha256
    ).digest()
    return f"{header_b64}.{payload_b64}.{_b64url_encode(signature)}"


def decode_access_token(token: str) -> Dict[str, Any]:
    settings = get_settings()
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("Malformed JWT token")

    header_b64, payload_b64, sig_b64 = parts
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    expected_sig = hmac.new(
        settings.jwt_secret_key.encode("utf-8"), signing_input, hashlib.sha256
    ).digest()
    actual_sig = _b64url_decode(sig_b64)
    if not hmac.compare_digest(expected_sig, actual_sig):
        raise ValueError("Invalid token signature")

    payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    now_ts = int(datetime.now(timezone.utc).timestamp())
    if payload.get("exp", 0) < now_ts:
        raise ValueError("Token has expired")
    if payload.get("type") != "access":
        raise ValueError("Invalid token type")
    return payload
