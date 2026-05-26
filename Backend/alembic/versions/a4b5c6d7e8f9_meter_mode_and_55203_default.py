"""add meter_mode column and switch default tax_business_code to 55203

Revision ID: a4b5c6d7e8f9
Revises: f3a4b5c6d7e8
Create Date: 2026-05-11 10:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "a4b5c6d7e8f9"
down_revision: Union[str, None] = "f3a4b5c6d7e8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "system_config",
        sa.Column("meter_mode", sa.String(length=10), nullable=False, server_default="MANUAL"),
    )

    bind = op.get_bind()
    if bind.dialect.name != "sqlite":
        op.alter_column(
            "system_config",
            "tax_business_code",
            existing_type=sa.String(length=10),
            existing_nullable=False,
            server_default="55203",
        )
        op.alter_column(
            "system_config",
            "tax_pit_rate",
            existing_type=sa.Float(),
            existing_nullable=False,
            server_default=sa.text("0.02"),
        )

    # Backfill: rows still on the old 6810/PIT 5% default move to the new
    # 55203/PIT 2% default. Admin overrides (different PIT rate) are kept.
    op.execute(
        """
        UPDATE system_config
           SET tax_business_code = '55203',
               tax_pit_rate = 0.02
         WHERE tax_business_code = '6810'
           AND tax_pit_rate BETWEEN 0.049 AND 0.051
        """
    )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "sqlite":
        op.alter_column(
            "system_config",
            "tax_business_code",
            existing_type=sa.String(length=10),
            existing_nullable=False,
            server_default="6810",
        )
        op.alter_column(
            "system_config",
            "tax_pit_rate",
            existing_type=sa.Float(),
            existing_nullable=False,
            server_default=sa.text("0.05"),
        )
        op.drop_column("system_config", "meter_mode")
