"""contract grace + sepay tx dedup

Revision ID: 1bdfb067f867
Revises: a905f6936d97
Create Date: 2026-05-21 14:07:40.978076

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '1bdfb067f867'
down_revision: Union[str, None] = 'a905f6936d97'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # contracts: grace period (months) + landlord-signed timestamp for stuck-cancel cron
    op.add_column(
        "contracts",
        sa.Column("max_debt_months", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column(
        "contracts",
        sa.Column("landlord_signed_at", sa.DateTime(timezone=True), nullable=True),
    )

    # payments: SePay webhook idempotency key
    op.add_column(
        "payments",
        sa.Column("sepay_tx_id", sa.BigInteger(), nullable=True),
    )
    op.create_index(
        "ix_payments_sepay_tx_id",
        "payments",
        ["sepay_tx_id"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ix_payments_sepay_tx_id", table_name="payments")
    op.drop_column("payments", "sepay_tx_id")
    op.drop_column("contracts", "landlord_signed_at")
    op.drop_column("contracts", "max_debt_months")
