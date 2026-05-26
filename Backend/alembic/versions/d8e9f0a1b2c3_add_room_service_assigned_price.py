"""add_assigned_price to room_services

Revision ID: d8e9f0a1b2c3
Revises: c6d7e8f9a0b1
Create Date: 2026-05-14 10:00:00.000000

Adds:
- room_services.assigned_price (Numeric, nullable) — per-room price override.
  When NULL the bill generator falls back to services.unit_price.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d8e9f0a1b2c3"
down_revision: Union[str, None] = "c6d7e8f9a0b1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "room_services",
        sa.Column("assigned_price", sa.Numeric(15, 2), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("room_services", "assigned_price")
