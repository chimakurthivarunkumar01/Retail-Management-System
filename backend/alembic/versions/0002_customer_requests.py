"""Add shop-scoped customer requests for unavailable products."""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0002_customer_requests"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "customer_requests",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("shop_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("product_name", sa.String(length=200), nullable=False),
        sa.Column(
            "requested_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["shop_id"], ["shops.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_customer_requests_shop_id", "customer_requests", ["shop_id"], unique=False
    )
    op.create_index(
        "ix_customer_requests_requested_at", "customer_requests", ["requested_at"], unique=False
    )


def downgrade() -> None:
    op.drop_index("ix_customer_requests_requested_at", table_name="customer_requests")
    op.drop_index("ix_customer_requests_shop_id", table_name="customer_requests")
    op.drop_table("customer_requests")