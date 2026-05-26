"""extend so_dien_nuoc.source to varchar(20)

Revision ID: f0a1b2c3d4e5
Revises: e9f0a1b2c3d4
Branch Labels: None
Depends On: None

The source column was originally created as VARCHAR(8) which fits MANUAL and IOT,
but the new LEGACY_BASELINE value (14 chars) requires at least VARCHAR(14).
Extend to VARCHAR(20) to match the ORM model definition.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f0a1b2c3d4e5"
down_revision: Union[str, None] = "e9f0a1b2c3d4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "so_dien_nuoc",
        "source",
        existing_type=sa.String(length=8),
        type_=sa.String(length=20),
        existing_nullable=False,
    )


def downgrade() -> None:
    op.alter_column(
        "so_dien_nuoc",
        "source",
        existing_type=sa.String(length=20),
        type_=sa.String(length=8),
        existing_nullable=False,
    )
