import uuid
from datetime import date
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import (
    Base,
    TenantMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)


class StockBatch(UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """
    Independent batch-wise stock record.
    Enforces FEFO (First Expired, First Out) and prevents negative remaining quantity.
    """

    __tablename__ = "stock_batches"
    __table_args__ = (
        CheckConstraint("qty_remaining >= 0", name="ck_stock_batches_qty_non_negative"),
        CheckConstraint("qty_received > 0", name="ck_stock_batches_qty_received_positive"),
        UniqueConstraint(
            "shop_id", "branch_id", "product_id", "batch_number",
            name="uq_stock_batches_branch_product_batch",
        ),
        Index(
            "ix_stock_batches_fefo_lookup",
            "shop_id", "branch_id", "product_id", "status", "expiry_date",
        ),
    )

    branch_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("branches.id", ondelete="CASCADE"), nullable=False, index=True
    )
    product_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    supplier_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("suppliers.id", ondelete="SET NULL"), nullable=True
    )
    purchase_order_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("purchase_orders.id", ondelete="SET NULL"), nullable=True
    )
    batch_number: Mapped[str] = mapped_column(String(80), nullable=False)
    qty_received: Mapped[int] = mapped_column(Integer, nullable=False)
    qty_remaining: Mapped[int] = mapped_column(Integer, nullable=False)
    purchase_date: Mapped[date] = mapped_column(Date, nullable=False)
    mfg_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    expiry_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True, index=True)
    purchase_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")


class InventoryTransaction(UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """Append-only stock movement ledger for full auditability."""

    __tablename__ = "inventory_transactions"
    __table_args__ = (
        Index("ix_inv_tx_branch_product_created", "shop_id", "branch_id", "product_id", "created_at"),
    )

    branch_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("branches.id", ondelete="CASCADE"), nullable=False
    )
    product_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("products.id", ondelete="CASCADE"), nullable=False
    )
    stock_batch_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("stock_batches.id", ondelete="SET NULL"), nullable=True
    )
    actor_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    tx_type: Mapped[str] = mapped_column(
        String(40), nullable=False
    )  # stock_in, sale, adjustment, damaged, return_in, transfer_out, transfer_in, expired_writeoff
    qty_delta: Mapped[int] = mapped_column(Integer, nullable=False)
    balance_after: Mapped[int] = mapped_column(Integer, nullable=False)
    reference_type: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    reference_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
