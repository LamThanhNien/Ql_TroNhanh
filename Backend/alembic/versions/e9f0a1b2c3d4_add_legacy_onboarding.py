"""add_legacy_onboarding

Revision ID: e9f0a1b2c3d4
Revises: d8e9f0a1b2c3
Create Date: 2026-05-16 10:00:00.000000

Adds (all additive, nullable, no breaking change):
- rooms.import_source                  VARCHAR(20)
- contracts.import_mode                VARCHAR(20)
- contracts.legacy_paper_url           VARCHAR(500)
- contracts.imported_at                DATETIME
- bills.import_origin                  VARCHAR(20)
- payments.payment_origin              VARCHAR(20)
- payments.customer_id                 INT FK customers.customer_id   (for deposit-without-bill)
- payments.bill_id                     made nullable
- onboarding_sessions                  new table

Downgrade caveat:
- Reverting will fail if any payments.bill_id IS NULL rows exist (the deposit-legacy
  rows this migration enables). Backfill or delete those rows before downgrade.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e9f0a1b2c3d4"
down_revision: Union[str, None] = "d8e9f0a1b2c3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("rooms", sa.Column("import_source", sa.String(20), nullable=True))

    op.add_column("contracts", sa.Column("import_mode", sa.String(20), nullable=True))
    op.add_column("contracts", sa.Column("legacy_paper_url", sa.String(500), nullable=True))
    op.add_column("contracts", sa.Column("imported_at", sa.DateTime(timezone=True), nullable=True))

    op.add_column("bills", sa.Column("import_origin", sa.String(20), nullable=True))

    op.add_column("payments", sa.Column("payment_origin", sa.String(20), nullable=True))
    op.add_column("payments", sa.Column("customer_id", sa.Integer, nullable=True))
    op.create_foreign_key(
        "fk_payments_customer_id",
        "payments", "customers",
        ["customer_id"], ["customer_id"],
    )
    op.alter_column("payments", "bill_id", existing_type=sa.Integer, nullable=True)

    op.create_table(
        "onboarding_sessions",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("landlord_account_id", sa.Integer, nullable=False),
        sa.Column("current_step", sa.Integer, nullable=False, server_default="1"),
        sa.Column("payload", sa.JSON, nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="IN_PROGRESS"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index("ix_onboarding_sessions_landlord", "onboarding_sessions", ["landlord_account_id"])
    op.create_foreign_key(
        "fk_onboarding_sessions_landlord",
        "onboarding_sessions", "accounts",
        ["landlord_account_id"], ["account_id"],
    )


def downgrade() -> None:
    op.drop_constraint("fk_onboarding_sessions_landlord", "onboarding_sessions", type_="foreignkey")
    op.drop_index("ix_onboarding_sessions_landlord", table_name="onboarding_sessions")
    op.drop_table("onboarding_sessions")
    op.alter_column("payments", "bill_id", existing_type=sa.Integer, nullable=False)
    op.drop_constraint("fk_payments_customer_id", "payments", type_="foreignkey")
    op.drop_column("payments", "customer_id")
    op.drop_column("payments", "payment_origin")
    op.drop_column("bills", "import_origin")
    op.drop_column("contracts", "imported_at")
    op.drop_column("contracts", "legacy_paper_url")
    op.drop_column("contracts", "import_mode")
    op.drop_column("rooms", "import_source")
