"""add_tax_pit_basis to system_config

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
Create Date: 2026-04-25 14:00:00.000000

Adds:
- system_config.tax_pit_basis ("EXCESS" | "FULL") — see TaxReportService for
  legal interpretation context.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'b2c3d4e5f6a7'
down_revision: Union[str, None] = 'a1b2c3d4e5f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'system_config',
        sa.Column(
            'tax_pit_basis', sa.String(length=20),
            nullable=False, server_default='EXCESS',
        ),
    )


def downgrade() -> None:
    op.drop_column('system_config', 'tax_pit_basis')
