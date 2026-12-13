from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, List, Optional
import uuid


@dataclass
class NotificationRecord:
    id: str
    shop_id: str
    notification_type: str
    severity: str
    title: str
    message: str
    dedup_key: str
    branch_id: Optional[str] = None
    user_id: Optional[str] = None
    is_read: bool = False
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class NotificationPreferenceRecord:
    user_id: str
    shop_id: str
    notification_type: str
    in_app_enabled: bool = True
    email_enabled: bool = True
    whatsapp_enabled: bool = False


@dataclass
class BranchRecord:
    id: str
    shop_id: str
    name: str
    code: str
    address: Optional[str] = None
    phone: Optional[str] = None
    is_main: bool = False
    is_active: bool = True


DEFAULT_NOTIFICATION_TYPES = (
    "expiry_warning",
    "product_expired",
    "low_stock",
    "out_of_stock",
    "purchase_order",
    "stock_adjustment",
)


class InMemoryIntelligenceRepository:
    def __init__(self, auth_repo=None) -> None:
        self.auth_repo = auth_repo
        self.notifications: Dict[str, NotificationRecord] = {}
        self.preferences: Dict[tuple[str, str], NotificationPreferenceRecord] = {}
        self.branches: Dict[str, BranchRecord] = {}

    def _sync_auth_branches(self, shop_id: str) -> None:
        if not self.auth_repo:
            return
        for b_id, b in self.auth_repo.branches.items():
            if b["shop_id"] == shop_id and b_id not in self.branches:
                self.branches[b_id] = BranchRecord(
                    id=b_id,
                    shop_id=b["shop_id"],
                    name=b["name"],
                    code=b["code"],
                    is_main=b.get("is_main", False),
                    is_active=True,
                )

    def create_notification_if_new(self, rec: NotificationRecord) -> bool:
        for existing in self.notifications.values():
            if existing.shop_id == rec.shop_id and existing.dedup_key == rec.dedup_key:
                return False
        self.notifications[rec.id] = rec
        return True

    def list_notifications(self, shop_id: str, unread_only: bool = False) -> List[NotificationRecord]:
        rows = [n for n in self.notifications.values() if n.shop_id == shop_id]
        if unread_only:
            rows = [n for n in rows if not n.is_read]
        return sorted(rows, key=lambda n: n.created_at, reverse=True)

    def mark_read(self, shop_id: str, notification_id: str) -> Optional[NotificationRecord]:
        n = self.notifications.get(notification_id)
        if n and n.shop_id == shop_id:
            n.is_read = True
            return n
        return None

    def mark_all_read(self, shop_id: str) -> int:
        count = 0
        for n in self.notifications.values():
            if n.shop_id == shop_id and not n.is_read:
                n.is_read = True
                count += 1
        return count

    def get_preferences(self, user_id: str, shop_id: str) -> List[NotificationPreferenceRecord]:
        out: List[NotificationPreferenceRecord] = []
        for ntype in DEFAULT_NOTIFICATION_TYPES:
            key = (user_id, ntype)
            out.append(
                self.preferences.get(
                    key,
                    NotificationPreferenceRecord(user_id=user_id, shop_id=shop_id, notification_type=ntype),
                )
            )
        return out

    def upsert_preferences(
        self, user_id: str, shop_id: str, items: List[NotificationPreferenceRecord]
    ) -> List[NotificationPreferenceRecord]:
        for item in items:
            self.preferences[(user_id, item.notification_type)] = item
        return self.get_preferences(user_id, shop_id)

    def create_branch(self, rec: BranchRecord) -> BranchRecord:
        self.branches[rec.id] = rec
        return rec

    def get_branch(self, shop_id: str, branch_id: str) -> Optional[BranchRecord]:
        self._sync_auth_branches(shop_id)
        b = self.branches.get(branch_id)
        return b if b and b.shop_id == shop_id else None

    def list_branches(self, shop_id: str) -> List[BranchRecord]:
        self._sync_auth_branches(shop_id)
        return [b for b in self.branches.values() if b.shop_id == shop_id]


class SQLAlchemyIntelligenceRepository:
    def __init__(self, db) -> None:
        self.db = db

    def create_notification_if_new(self, rec: NotificationRecord) -> bool:
        from sqlalchemy import select
        from app.models.operations import Notification

        existing = self.db.scalar(
            select(Notification).where(
                Notification.shop_id == uuid.UUID(rec.shop_id),
                Notification.dedup_key == rec.dedup_key,
            )
        )
        if existing:
            return False
        row = Notification(
            id=uuid.UUID(rec.id),
            shop_id=uuid.UUID(rec.shop_id),
            branch_id=uuid.UUID(rec.branch_id) if rec.branch_id else None,
            user_id=uuid.UUID(rec.user_id) if rec.user_id else None,
            notification_type=rec.notification_type,
            severity=rec.severity,
            title=rec.title,
            message=rec.message,
            dedup_key=rec.dedup_key,
            is_read=False,
        )
        self.db.add(row)
        self.db.commit()
        return True

    def list_notifications(self, shop_id: str, unread_only: bool = False) -> List[NotificationRecord]:
        from sqlalchemy import select
        from app.models.operations import Notification

        stmt = select(Notification).where(Notification.shop_id == uuid.UUID(shop_id))
        if unread_only:
            stmt = stmt.where(Notification.is_read.is_(False))
        rows = self.db.scalars(stmt.order_by(Notification.created_at.desc())).all()
        return [
            NotificationRecord(
                id=str(r.id), shop_id=str(r.shop_id),
                branch_id=str(r.branch_id) if r.branch_id else None,
                user_id=str(r.user_id) if r.user_id else None,
                notification_type=r.notification_type, severity=r.severity,
                title=r.title, message=r.message, dedup_key=r.dedup_key,
                is_read=r.is_read, created_at=r.created_at,
            )
            for r in rows
        ]

    def mark_read(self, shop_id: str, notification_id: str) -> Optional[NotificationRecord]:
        from sqlalchemy import select
        from app.models.operations import Notification

        r = self.db.scalar(
            select(Notification).where(
                Notification.shop_id == uuid.UUID(shop_id),
                Notification.id == uuid.UUID(notification_id),
            )
        )
        if not r:
            return None
        r.is_read = True
        self.db.commit()
        return NotificationRecord(
            id=str(r.id), shop_id=str(r.shop_id),
            branch_id=str(r.branch_id) if r.branch_id else None,
            user_id=str(r.user_id) if r.user_id else None,
            notification_type=r.notification_type, severity=r.severity,
            title=r.title, message=r.message, dedup_key=r.dedup_key,
            is_read=r.is_read, created_at=r.created_at,
        )

    def mark_all_read(self, shop_id: str) -> int:
        from sqlalchemy import select
        from app.models.operations import Notification

        rows = self.db.scalars(
            select(Notification).where(
                Notification.shop_id == uuid.UUID(shop_id), Notification.is_read.is_(False)
            )
        ).all()
        for r in rows:
            r.is_read = True
        self.db.commit()
        return len(rows)

    def get_preferences(self, user_id: str, shop_id: str) -> List[NotificationPreferenceRecord]:
        from sqlalchemy import select
        from app.models.operations import NotificationPreference

        rows = self.db.scalars(
            select(NotificationPreference).where(NotificationPreference.user_id == uuid.UUID(user_id))
        ).all()
        existing = {r.notification_type: r for r in rows}
        out: List[NotificationPreferenceRecord] = []
        for ntype in DEFAULT_NOTIFICATION_TYPES:
            if ntype in existing:
                r = existing[ntype]
                out.append(
                    NotificationPreferenceRecord(
                        user_id=user_id,
                        shop_id=shop_id,
                        notification_type=ntype,
                        in_app_enabled=r.in_app_enabled,
                        email_enabled=r.email_enabled,
                        whatsapp_enabled=r.whatsapp_enabled,
                    )
                )
            else:
                out.append(
                    NotificationPreferenceRecord(
                        user_id=user_id, shop_id=shop_id, notification_type=ntype
                    )
                )
        return out

    def upsert_preferences(
        self, user_id: str, shop_id: str, items: List[NotificationPreferenceRecord]
    ) -> List[NotificationPreferenceRecord]:
        from sqlalchemy import select
        from app.models.operations import NotificationPreference

        for item in items:
            row = self.db.scalar(
                select(NotificationPreference).where(
                    NotificationPreference.user_id == uuid.UUID(user_id),
                    NotificationPreference.notification_type == item.notification_type,
                )
            )
            if row is None:
                row = NotificationPreference(
                    shop_id=uuid.UUID(shop_id),
                    user_id=uuid.UUID(user_id),
                    notification_type=item.notification_type,
                    in_app_enabled=item.in_app_enabled,
                    email_enabled=item.email_enabled,
                    whatsapp_enabled=item.whatsapp_enabled,
                )
                self.db.add(row)
            else:
                row.in_app_enabled = item.in_app_enabled
                row.email_enabled = item.email_enabled
                row.whatsapp_enabled = item.whatsapp_enabled
        self.db.commit()
        return self.get_preferences(user_id, shop_id)

    def create_branch(self, rec: BranchRecord) -> BranchRecord:
        from app.models.tenancy import Branch

        row = Branch(
            id=uuid.UUID(rec.id), shop_id=uuid.UUID(rec.shop_id), name=rec.name,
            code=rec.code, address=rec.address, phone=rec.phone,
            is_main=rec.is_main, is_active=rec.is_active,
        )
        self.db.add(row)
        self.db.commit()
        return rec

    def get_branch(self, shop_id: str, branch_id: str) -> Optional[BranchRecord]:
        from sqlalchemy import select
        from app.models.tenancy import Branch

        r = self.db.scalar(
            select(Branch).where(
                Branch.shop_id == uuid.UUID(shop_id),
                Branch.id == uuid.UUID(branch_id),
                Branch.deleted_at.is_(None),
            )
        )
        if not r:
            return None
        return BranchRecord(
            id=str(r.id), shop_id=str(r.shop_id), name=r.name, code=r.code,
            address=r.address, phone=r.phone, is_main=r.is_main, is_active=r.is_active,
        )

    def list_branches(self, shop_id: str) -> List[BranchRecord]:
        from sqlalchemy import select
        from app.models.tenancy import Branch

        rows = self.db.scalars(
            select(Branch).where(Branch.shop_id == uuid.UUID(shop_id), Branch.deleted_at.is_(None))
        ).all()
        return [
            BranchRecord(
                id=str(r.id), shop_id=str(r.shop_id), name=r.name, code=r.code,
                address=r.address, phone=r.phone, is_main=r.is_main, is_active=r.is_active,
            )
            for r in rows
        ]
