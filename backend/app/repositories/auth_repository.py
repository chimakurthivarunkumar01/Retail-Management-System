from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Protocol
import re
import uuid


@dataclass
class ShopRecord:
    id: str
    name: str
    slug: str
    business_type: str = "grocery"
    currency: str = "INR"
    timezone: str = "Asia/Kolkata"
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    is_active: bool = True
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class UserRecord:
    id: str
    full_name: str
    email: str
    password_hash: str
    role_name: str
    shop_id: Optional[str]
    shop_name: Optional[str]
    branch_id: Optional[str]
    phone: Optional[str] = None
    is_active: bool = True
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    last_login_at: Optional[datetime] = None


@dataclass
class RefreshTokenRecord:
    id: str
    user_id: str
    token_hash: str
    expires_at: datetime
    revoked_at: Optional[datetime] = None


@dataclass
class PasswordResetRecord:
    id: str
    user_id: str
    token_hash: str
    expires_at: datetime
    used_at: Optional[datetime] = None


@dataclass
class AuditLogRecord:
    id: str
    shop_id: Optional[str]
    actor_user_id: Optional[str]
    action: str
    resource_type: str
    resource_id: Optional[str] = None
    before_json: Optional[Dict[str, Any]] = None
    after_json: Optional[Dict[str, Any]] = None
    ip_address: Optional[str] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class AuthRepository(Protocol):
    def get_user_by_email(self, email: str) -> Optional[UserRecord]: ...
    def get_user_by_id(self, user_id: str) -> Optional[UserRecord]: ...
    def create_owner_with_shop(
        self,
        *,
        full_name: str,
        email: str,
        password_hash: str,
        phone: Optional[str],
        shop_name: str,
        business_type: str,
        branch_name: str,
    ) -> UserRecord: ...
    def create_staff_user(
        self,
        *,
        shop_id: str,
        branch_id: Optional[str],
        role_name: str,
        full_name: str,
        email: str,
        password_hash: str,
        phone: Optional[str],
    ) -> UserRecord: ...
    def list_users_by_shop(self, shop_id: str) -> List[UserRecord]: ...
    def update_user_profile(self, user_id: str, full_name: Optional[str], phone: Optional[str]) -> Optional[UserRecord]: ...
    def update_staff_user(
        self,
        shop_id: str,
        user_id: str,
        *,
        full_name: Optional[str] = None,
        phone: Optional[str] = None,
        role_name: Optional[str] = None,
        branch_id: Optional[str] = None,
        is_active: Optional[bool] = None,
    ) -> Optional[UserRecord]: ...
    def get_shop(self, shop_id: str) -> Optional[ShopRecord]: ...
    def get_shop_by_slug(self, slug: str) -> Optional[ShopRecord]: ...
    def update_shop(self, shop_id: str, updates: Dict[str, Any]) -> Optional[ShopRecord]: ...
    def update_user_password(self, user_id: str, new_password_hash: str) -> None: ...
    def update_last_login(self, user_id: str) -> None: ...
    def save_refresh_token(self, user_id: str, token_hash: str, expires_at: datetime) -> RefreshTokenRecord: ...
    def get_refresh_token(self, token_hash: str) -> Optional[RefreshTokenRecord]: ...
    def list_user_sessions(self, user_id: str) -> List[RefreshTokenRecord]: ...
    def revoke_session_by_id(self, user_id: str, session_id: str) -> bool: ...
    def revoke_refresh_token(self, token_hash: str) -> None: ...
    def revoke_all_user_refresh_tokens(self, user_id: str) -> None: ...
    def save_password_reset_token(self, user_id: str, token_hash: str, expires_at: datetime) -> PasswordResetRecord: ...
    def get_password_reset_token(self, token_hash: str) -> Optional[PasswordResetRecord]: ...
    def mark_password_reset_used(self, token_hash: str) -> None: ...
    def get_platform_stats(self) -> Dict[str, int]: ...
    def list_all_shops(self) -> List[ShopRecord]: ...
    def set_shop_active(self, shop_id: str, is_active: bool) -> Optional[ShopRecord]: ...
    def list_all_users(self) -> List[UserRecord]: ...
    def set_user_active(self, user_id: str, is_active: bool) -> Optional[UserRecord]: ...
    def add_audit_log(self, rec: AuditLogRecord) -> AuditLogRecord: ...
    def list_audit_logs(self, shop_id: Optional[str] = None, limit: int = 100) -> List[AuditLogRecord]: ...


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return f"{slug or 'shop'}-{uuid.uuid4().hex[:6]}"


class InMemoryAuthRepository:
    """Deterministic in-memory repository strictly for automated unit tests."""

    def __init__(self) -> None:
        self.shops: Dict[str, ShopRecord] = {}
        self.branches: Dict[str, Dict] = {}
        self.users: Dict[str, UserRecord] = {}
        self.refresh_tokens: Dict[str, RefreshTokenRecord] = {}
        self.reset_tokens: Dict[str, PasswordResetRecord] = {}
        self.audit_logs: List[AuditLogRecord] = []

    def get_user_by_email(self, email: str) -> Optional[UserRecord]:
        normalized = email.strip().lower()
        for user in self.users.values():
            if user.email == normalized:
                return user
        return None

    def get_user_by_id(self, user_id: str) -> Optional[UserRecord]:
        return self.users.get(user_id)

    def create_owner_with_shop(
        self,
        *,
        full_name: str,
        email: str,
        password_hash: str,
        phone: Optional[str],
        shop_name: str,
        business_type: str,
        branch_name: str,
    ) -> UserRecord:
        shop_id = str(uuid.uuid4())
        branch_id = str(uuid.uuid4())
        user_id = str(uuid.uuid4())

        self.shops[shop_id] = ShopRecord(
            id=shop_id,
            name=shop_name.strip(),
            slug=_slugify(shop_name),
            business_type=business_type,
        )
        self.branches[branch_id] = {
            "id": branch_id,
            "shop_id": shop_id,
            "name": branch_name,
            "code": "MAIN",
            "is_main": True,
        }
        user = UserRecord(
            id=user_id,
            full_name=full_name.strip(),
            email=email.strip().lower(),
            password_hash=password_hash,
            role_name="shop_owner",
            shop_id=shop_id,
            shop_name=shop_name.strip(),
            branch_id=branch_id,
            phone=phone,
        )
        self.users[user_id] = user
        return user

    def create_staff_user(
        self,
        *,
        shop_id: str,
        branch_id: Optional[str],
        role_name: str,
        full_name: str,
        email: str,
        password_hash: str,
        phone: Optional[str],
    ) -> UserRecord:
        user_id = str(uuid.uuid4())
        shop = self.shops.get(shop_id)
        user = UserRecord(
            id=user_id,
            full_name=full_name.strip(),
            email=email.strip().lower(),
            password_hash=password_hash,
            role_name=role_name,
            shop_id=shop_id,
            shop_name=shop.name if shop else None,
            branch_id=branch_id,
            phone=phone,
        )
        self.users[user_id] = user
        return user

    def list_users_by_shop(self, shop_id: str) -> List[UserRecord]:
        return [u for u in self.users.values() if u.shop_id == shop_id]

    def update_user_profile(
        self, user_id: str, full_name: Optional[str], phone: Optional[str]
    ) -> Optional[UserRecord]:
        u = self.users.get(user_id)
        if not u:
            return None
        if full_name is not None:
            u.full_name = full_name.strip()
        if phone is not None:
            u.phone = phone
        return u

    def update_staff_user(
        self,
        shop_id: str,
        user_id: str,
        *,
        full_name: Optional[str] = None,
        phone: Optional[str] = None,
        role_name: Optional[str] = None,
        branch_id: Optional[str] = None,
        is_active: Optional[bool] = None,
    ) -> Optional[UserRecord]:
        u = self.users.get(user_id)
        if not u or u.shop_id != shop_id:
            return None
        if full_name is not None:
            u.full_name = full_name.strip()
        if phone is not None:
            u.phone = phone
        if role_name is not None:
            u.role_name = role_name
        if branch_id is not None:
            u.branch_id = branch_id
        if is_active is not None:
            u.is_active = is_active
        return u

    def get_shop(self, shop_id: str) -> Optional[ShopRecord]:
        return self.shops.get(shop_id)

    def get_shop_by_slug(self, slug: str) -> Optional[ShopRecord]:
        for s in self.shops.values():
            if s.slug == slug and s.is_active:
                return s
        return None

    def update_shop(self, shop_id: str, updates: Dict[str, Any]) -> Optional[ShopRecord]:
        s = self.shops.get(shop_id)
        if not s:
            return None
        for k, v in updates.items():
            if hasattr(s, k) and v is not None:
                setattr(s, k, v)
        return s

    def update_user_password(self, user_id: str, new_password_hash: str) -> None:
        if user_id in self.users:
            self.users[user_id].password_hash = new_password_hash

    def update_last_login(self, user_id: str) -> None:
        if user_id in self.users:
            self.users[user_id].last_login_at = datetime.now(timezone.utc)

    def save_refresh_token(self, user_id: str, token_hash: str, expires_at: datetime) -> RefreshTokenRecord:
        rec = RefreshTokenRecord(
            id=str(uuid.uuid4()),
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
        self.refresh_tokens[token_hash] = rec
        return rec

    def get_refresh_token(self, token_hash: str) -> Optional[RefreshTokenRecord]:
        return self.refresh_tokens.get(token_hash)

    def list_user_sessions(self, user_id: str) -> List[RefreshTokenRecord]:
        return [r for r in self.refresh_tokens.values() if r.user_id == user_id]

    def revoke_session_by_id(self, user_id: str, session_id: str) -> bool:
        for r in self.refresh_tokens.values():
            if r.id == session_id and r.user_id == user_id and r.revoked_at is None:
                r.revoked_at = datetime.now(timezone.utc)
                return True
        return False

    def revoke_refresh_token(self, token_hash: str) -> None:
        if token_hash in self.refresh_tokens:
            self.refresh_tokens[token_hash].revoked_at = datetime.now(timezone.utc)

    def revoke_all_user_refresh_tokens(self, user_id: str) -> None:
        now = datetime.now(timezone.utc)
        for rec in self.refresh_tokens.values():
            if rec.user_id == user_id and rec.revoked_at is None:
                rec.revoked_at = now

    def save_password_reset_token(self, user_id: str, token_hash: str, expires_at: datetime) -> PasswordResetRecord:
        rec = PasswordResetRecord(
            id=str(uuid.uuid4()),
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
        self.reset_tokens[token_hash] = rec
        return rec

    def get_password_reset_token(self, token_hash: str) -> Optional[PasswordResetRecord]:
        return self.reset_tokens.get(token_hash)

    def mark_password_reset_used(self, token_hash: str) -> None:
        if token_hash in self.reset_tokens:
            self.reset_tokens[token_hash].used_at = datetime.now(timezone.utc)

    def get_platform_stats(self) -> Dict[str, int]:
        shops = list(self.shops.values())
        users = list(self.users.values())
        return {
            "total_registered_shops": len(shops),
            "active_shops": sum(1 for s in shops if s.is_active),
            "total_registered_users": len(users),
            "active_users": sum(1 for u in users if u.is_active),
        }

    def list_all_shops(self) -> List[ShopRecord]:
        return list(self.shops.values())

    def set_shop_active(self, shop_id: str, is_active: bool) -> Optional[ShopRecord]:
        s = self.shops.get(shop_id)
        if not s:
            return None
        s.is_active = is_active
        return s

    def list_all_users(self) -> List[UserRecord]:
        return list(self.users.values())

    def set_user_active(self, user_id: str, is_active: bool) -> Optional[UserRecord]:
        u = self.users.get(user_id)
        if not u:
            return None
        u.is_active = is_active
        return u

    def add_audit_log(self, rec: AuditLogRecord) -> AuditLogRecord:
        self.audit_logs.append(rec)
        return rec

    def list_audit_logs(self, shop_id: Optional[str] = None, limit: int = 100) -> List[AuditLogRecord]:
        logs = self.audit_logs
        if shop_id:
            logs = [l for l in logs if l.shop_id == shop_id]
        return sorted(logs, key=lambda l: l.created_at, reverse=True)[:limit]


class SQLAlchemyAuthRepository:
    """Production PostgreSQL repository backed by SQLAlchemy 2.0 Session."""

    def __init__(self, db) -> None:
        self.db = db

    def _to_user_record(self, user) -> UserRecord:
        return UserRecord(
            id=str(user.id),
            full_name=user.full_name,
            email=user.email,
            password_hash=user.password_hash,
            role_name=user.role.name,
            shop_id=str(user.shop_id) if user.shop_id else None,
            shop_name=user.shop.name if user.shop else None,
            branch_id=str(user.branch_id) if user.branch_id else None,
            phone=user.phone,
            is_active=user.is_active,
            created_at=user.created_at,
            last_login_at=user.last_login_at,
        )

    def _to_shop_record(self, s) -> ShopRecord:
        return ShopRecord(
            id=str(s.id),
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

    def _get_or_create_role(self, role_name: str):
        from sqlalchemy import select
        from app.models.tenancy import Role

        role = self.db.scalar(select(Role).where(Role.name == role_name))
        if role is None:
            role = Role(name=role_name, description=f"Auto-seeded {role_name} role")
            self.db.add(role)
            self.db.flush()
        return role

    def get_user_by_email(self, email: str) -> Optional[UserRecord]:
        from sqlalchemy import select
        from app.models.tenancy import User

        user = self.db.scalar(
            select(User).where(User.email == email.strip().lower(), User.deleted_at.is_(None))
        )
        return self._to_user_record(user) if user else None

    def get_user_by_id(self, user_id: str) -> Optional[UserRecord]:
        from sqlalchemy import select
        from app.models.tenancy import User

        user = self.db.scalar(
            select(User).where(User.id == uuid.UUID(user_id), User.deleted_at.is_(None))
        )
        return self._to_user_record(user) if user else None

    def create_owner_with_shop(
        self,
        *,
        full_name: str,
        email: str,
        password_hash: str,
        phone: Optional[str],
        shop_name: str,
        business_type: str,
        branch_name: str,
    ) -> UserRecord:
        from app.models.tenancy import Branch, Shop, User

        owner_role = self._get_or_create_role("shop_owner")
        shop = Shop(name=shop_name.strip(), slug=_slugify(shop_name), business_type=business_type)
        self.db.add(shop)
        self.db.flush()

        branch = Branch(shop_id=shop.id, name=branch_name.strip(), code="MAIN", is_main=True)
        self.db.add(branch)
        self.db.flush()

        user = User(
            shop_id=shop.id,
            branch_id=branch.id,
            role_id=owner_role.id,
            full_name=full_name.strip(),
            email=email.strip().lower(),
            phone=phone,
            password_hash=password_hash,
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return self._to_user_record(user)

    def create_staff_user(
        self,
        *,
        shop_id: str,
        branch_id: Optional[str],
        role_name: str,
        full_name: str,
        email: str,
        password_hash: str,
        phone: Optional[str],
    ) -> UserRecord:
        from app.models.tenancy import User

        role = self._get_or_create_role(role_name)
        user = User(
            shop_id=uuid.UUID(shop_id),
            branch_id=uuid.UUID(branch_id) if branch_id else None,
            role_id=role.id,
            full_name=full_name.strip(),
            email=email.strip().lower(),
            phone=phone,
            password_hash=password_hash,
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return self._to_user_record(user)

    def list_users_by_shop(self, shop_id: str) -> List[UserRecord]:
        from sqlalchemy import select
        from app.models.tenancy import User

        rows = self.db.scalars(
            select(User).where(User.shop_id == uuid.UUID(shop_id), User.deleted_at.is_(None))
        ).all()
        return [self._to_user_record(u) for u in rows]

    def update_user_profile(
        self, user_id: str, full_name: Optional[str], phone: Optional[str]
    ) -> Optional[UserRecord]:
        from sqlalchemy import select
        from app.models.tenancy import User

        user = self.db.scalar(select(User).where(User.id == uuid.UUID(user_id), User.deleted_at.is_(None)))
        if not user:
            return None
        if full_name is not None:
            user.full_name = full_name.strip()
        if phone is not None:
            user.phone = phone
        self.db.commit()
        self.db.refresh(user)
        return self._to_user_record(user)

    def update_staff_user(
        self,
        shop_id: str,
        user_id: str,
        *,
        full_name: Optional[str] = None,
        phone: Optional[str] = None,
        role_name: Optional[str] = None,
        branch_id: Optional[str] = None,
        is_active: Optional[bool] = None,
    ) -> Optional[UserRecord]:
        from sqlalchemy import select
        from app.models.tenancy import User

        user = self.db.scalar(
            select(User).where(
                User.shop_id == uuid.UUID(shop_id),
                User.id == uuid.UUID(user_id),
                User.deleted_at.is_(None),
            )
        )
        if not user:
            return None
        if full_name is not None:
            user.full_name = full_name.strip()
        if phone is not None:
            user.phone = phone
        if role_name is not None:
            role = self._get_or_create_role(role_name)
            user.role_id = role.id
        if branch_id is not None:
            user.branch_id = uuid.UUID(branch_id)
        if is_active is not None:
            user.is_active = is_active
        self.db.commit()
        self.db.refresh(user)
        return self._to_user_record(user)

    def get_shop(self, shop_id: str) -> Optional[ShopRecord]:
        from sqlalchemy import select
        from app.models.tenancy import Shop

        s = self.db.scalar(select(Shop).where(Shop.id == uuid.UUID(shop_id), Shop.deleted_at.is_(None)))
        return self._to_shop_record(s) if s else None

    def get_shop_by_slug(self, slug: str) -> Optional[ShopRecord]:
        from sqlalchemy import select
        from app.models.tenancy import Shop

        s = self.db.scalar(
            select(Shop).where(Shop.slug == slug, Shop.is_active.is_(True), Shop.deleted_at.is_(None))
        )
        return self._to_shop_record(s) if s else None

    def update_shop(self, shop_id: str, updates: Dict[str, Any]) -> Optional[ShopRecord]:
        from sqlalchemy import select
        from app.models.tenancy import Shop

        s = self.db.scalar(select(Shop).where(Shop.id == uuid.UUID(shop_id), Shop.deleted_at.is_(None)))
        if not s:
            return None
        for k, v in updates.items():
            if hasattr(s, k) and v is not None:
                setattr(s, k, v)
        self.db.commit()
        self.db.refresh(s)
        return self._to_shop_record(s)

    def update_user_password(self, user_id: str, new_password_hash: str) -> None:
        from sqlalchemy import select
        from app.models.tenancy import User

        user = self.db.scalar(select(User).where(User.id == uuid.UUID(user_id)))
        if user:
            user.password_hash = new_password_hash
            self.db.commit()

    def update_last_login(self, user_id: str) -> None:
        from sqlalchemy import select
        from app.models.tenancy import User

        user = self.db.scalar(select(User).where(User.id == uuid.UUID(user_id)))
        if user:
            user.last_login_at = datetime.now(timezone.utc)
            self.db.commit()

    def save_refresh_token(self, user_id: str, token_hash: str, expires_at: datetime) -> RefreshTokenRecord:
        from app.models.tenancy import RefreshToken

        row = RefreshToken(user_id=uuid.UUID(user_id), token_hash=token_hash, expires_at=expires_at)
        self.db.add(row)
        self.db.commit()
        return RefreshTokenRecord(
            id=str(row.id),
            user_id=str(row.user_id),
            token_hash=row.token_hash,
            expires_at=row.expires_at,
            revoked_at=row.revoked_at,
        )

    def get_refresh_token(self, token_hash: str) -> Optional[RefreshTokenRecord]:
        from sqlalchemy import select
        from app.models.tenancy import RefreshToken

        row = self.db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
        if not row:
            return None
        return RefreshTokenRecord(
            id=str(row.id),
            user_id=str(row.user_id),
            token_hash=row.token_hash,
            expires_at=row.expires_at,
            revoked_at=row.revoked_at,
        )

    def list_user_sessions(self, user_id: str) -> List[RefreshTokenRecord]:
        from sqlalchemy import select
        from app.models.tenancy import RefreshToken

        rows = self.db.scalars(
            select(RefreshToken)
            .where(RefreshToken.user_id == uuid.UUID(user_id))
            .order_by(RefreshToken.created_at.desc())
        ).all()
        return [
            RefreshTokenRecord(
                id=str(r.id),
                user_id=str(r.user_id),
                token_hash=r.token_hash,
                expires_at=r.expires_at,
                revoked_at=r.revoked_at,
            )
            for r in rows
        ]

    def revoke_session_by_id(self, user_id: str, session_id: str) -> bool:
        from sqlalchemy import select
        from app.models.tenancy import RefreshToken

        row = self.db.scalar(
            select(RefreshToken).where(
                RefreshToken.id == uuid.UUID(session_id),
                RefreshToken.user_id == uuid.UUID(user_id),
            )
        )
        if row and row.revoked_at is None:
            row.revoked_at = datetime.now(timezone.utc)
            self.db.commit()
            return True
        return False

    def revoke_refresh_token(self, token_hash: str) -> None:
        from sqlalchemy import select
        from app.models.tenancy import RefreshToken

        row = self.db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
        if row and row.revoked_at is None:
            row.revoked_at = datetime.now(timezone.utc)
            self.db.commit()

    def revoke_all_user_refresh_tokens(self, user_id: str) -> None:
        from sqlalchemy import select
        from app.models.tenancy import RefreshToken

        rows = self.db.scalars(
            select(RefreshToken).where(
                RefreshToken.user_id == uuid.UUID(user_id), RefreshToken.revoked_at.is_(None)
            )
        ).all()
        now = datetime.now(timezone.utc)
        for row in rows:
            row.revoked_at = now
        self.db.commit()

    def save_password_reset_token(self, user_id: str, token_hash: str, expires_at: datetime) -> PasswordResetRecord:
        from app.models.tenancy import PasswordResetToken

        row = PasswordResetToken(user_id=uuid.UUID(user_id), token_hash=token_hash, expires_at=expires_at)
        self.db.add(row)
        self.db.commit()
        return PasswordResetRecord(
            id=str(row.id),
            user_id=str(row.user_id),
            token_hash=row.token_hash,
            expires_at=row.expires_at,
            used_at=row.used_at,
        )

    def get_password_reset_token(self, token_hash: str) -> Optional[PasswordResetRecord]:
        from sqlalchemy import select
        from app.models.tenancy import PasswordResetToken

        row = self.db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash))
        if not row:
            return None
        return PasswordResetRecord(
            id=str(row.id),
            user_id=str(row.user_id),
            token_hash=row.token_hash,
            expires_at=row.expires_at,
            used_at=row.used_at,
        )

    def mark_password_reset_used(self, token_hash: str) -> None:
        from sqlalchemy import select
        from app.models.tenancy import PasswordResetToken

        row = self.db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash))
        if row:
            row.used_at = datetime.now(timezone.utc)
            self.db.commit()

    def get_platform_stats(self) -> Dict[str, int]:
        from sqlalchemy import func, select
        from app.models.tenancy import Shop, User

        total_shops = self.db.scalar(select(func.count(Shop.id)).where(Shop.deleted_at.is_(None))) or 0
        active_shops = (
            self.db.scalar(select(func.count(Shop.id)).where(Shop.deleted_at.is_(None), Shop.is_active.is_(True)))
            or 0
        )
        total_users = self.db.scalar(select(func.count(User.id)).where(User.deleted_at.is_(None))) or 0
        active_users = (
            self.db.scalar(select(func.count(User.id)).where(User.deleted_at.is_(None), User.is_active.is_(True)))
            or 0
        )
        return {
            "total_registered_shops": int(total_shops),
            "active_shops": int(active_shops),
            "total_registered_users": int(total_users),
            "active_users": int(active_users),
        }

    def list_all_shops(self) -> List[ShopRecord]:
        from sqlalchemy import select
        from app.models.tenancy import Shop

        rows = self.db.scalars(select(Shop).where(Shop.deleted_at.is_(None)).order_by(Shop.created_at.desc())).all()
        return [self._to_shop_record(s) for s in rows]

    def set_shop_active(self, shop_id: str, is_active: bool) -> Optional[ShopRecord]:
        from sqlalchemy import select
        from app.models.tenancy import Shop

        s = self.db.scalar(select(Shop).where(Shop.id == uuid.UUID(shop_id), Shop.deleted_at.is_(None)))
        if not s:
            return None
        s.is_active = is_active
        self.db.commit()
        self.db.refresh(s)
        return self._to_shop_record(s)

    def list_all_users(self) -> List[UserRecord]:
        from sqlalchemy import select
        from app.models.tenancy import User

        rows = self.db.scalars(select(User).where(User.deleted_at.is_(None)).order_by(User.created_at.desc())).all()
        return [self._to_user_record(u) for u in rows]

    def set_user_active(self, user_id: str, is_active: bool) -> Optional[UserRecord]:
        from sqlalchemy import select
        from app.models.tenancy import User

        u = self.db.scalar(select(User).where(User.id == uuid.UUID(user_id), User.deleted_at.is_(None)))
        if not u:
            return None
        u.is_active = is_active
        self.db.commit()
        self.db.refresh(u)
        return self._to_user_record(u)

    def add_audit_log(self, rec: AuditLogRecord) -> AuditLogRecord:
        from app.models.operations import AuditLog

        row = AuditLog(
            id=uuid.UUID(rec.id),
            shop_id=uuid.UUID(rec.shop_id) if rec.shop_id else None,
            actor_user_id=uuid.UUID(rec.actor_user_id) if rec.actor_user_id else None,
            action=rec.action,
            resource_type=rec.resource_type,
            resource_id=rec.resource_id,
            before_json=rec.before_json,
            after_json=rec.after_json,
            ip_address=rec.ip_address,
        )
        self.db.add(row)
        self.db.commit()
        return rec

    def list_audit_logs(self, shop_id: Optional[str] = None, limit: int = 100) -> List[AuditLogRecord]:
        from sqlalchemy import select
        from app.models.operations import AuditLog

        stmt = select(AuditLog)
        if shop_id:
            stmt = stmt.where(AuditLog.shop_id == uuid.UUID(shop_id))
        rows = self.db.scalars(stmt.order_by(AuditLog.created_at.desc()).limit(limit)).all()
        return [
            AuditLogRecord(
                id=str(r.id),
                shop_id=str(r.shop_id) if r.shop_id else None,
                actor_user_id=str(r.actor_user_id) if r.actor_user_id else None,
                action=r.action,
                resource_type=r.resource_type,
                resource_id=r.resource_id,
                before_json=r.before_json,
                after_json=r.after_json,
                ip_address=r.ip_address,
                created_at=r.created_at,
            )
            for r in rows
        ]
