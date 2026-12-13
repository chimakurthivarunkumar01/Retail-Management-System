"""Initial SmartRetail schema and default RBAC roles

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-04 00:00:00.000000
"""
from typing import Sequence, Union
import uuid
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa

from app.models import Base

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

DEFAULT_ROLES = [
    ("super_admin", "Platform-level administrator with controlled administrative access"),
    ("shop_owner", "Full owner control over their own shop, branches, staff, and reports"),
    ("store_manager", "Manages branch inventory, staff operations, purchases, and expiry"),
    ("inventory_staff", "Manages products, stock-in batches, adjustments, and expiry checks"),
    ("billing_staff", "Operates POS billing, invoices, returns, and customer availability lookup"),
]


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(
        bind=bind,
        tables=[table for table in Base.metadata.sorted_tables if table.name != "customer_requests"],
    )

    roles_table = sa.table(
        "roles",
        sa.column("id", sa.Uuid(as_uuid=True)),
        sa.column("name", sa.String),
        sa.column("description", sa.String),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
    )
    now = datetime.now(timezone.utc)
    op.bulk_insert(
        roles_table,
        [
            {
                "id": uuid.uuid4(),
                "name": name,
                "description": desc,
                "created_at": now,
                "updated_at": now,
            }
            for name, desc in DEFAULT_ROLES
        ],
    )


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
