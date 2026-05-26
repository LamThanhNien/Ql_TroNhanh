"""add utility iot confirmation fields

Revision ID: f3a4b5c6d7e8
Revises: f2a3b4c5d6e7
Create Date: 2026-05-09 11:30:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "f3a4b5c6d7e8"
down_revision: Union[str, None] = "f2a3b4c5d6e7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "so_dien_nuoc",
        sa.Column("source", sa.String(length=20), nullable=False, server_default="MANUAL"),
    )
    op.add_column(
        "so_dien_nuoc",
        sa.Column("confirmation_status", sa.String(length=30), nullable=False, server_default="CONFIRMED"),
    )
    op.add_column("so_dien_nuoc", sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("so_dien_nuoc", "confirmed_at")
    op.drop_column("so_dien_nuoc", "confirmation_status")
    op.drop_column("so_dien_nuoc", "source")
