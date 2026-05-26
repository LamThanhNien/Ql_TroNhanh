"""add_contract_immutability fields (content_hash, version)

Revision ID: c3d4e5f6a7b8
Revises: b2c3d4e5f6a7
Create Date: 2026-05-02 18:30:00.000000

Adds:
- contracts.content_hash (varchar 64, nullable) — SHA256 fingerprint frozen at
  landlord_sign() time. Used for tamper-detection (civil law evidence).
- contracts.version (int, default 1) — bumped on renew to differentiate
  amendments from the original.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'c3d4e5f6a7b8'
down_revision: Union[str, None] = 'b2c3d4e5f6a7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('contracts', sa.Column('content_hash', sa.String(length=64), nullable=True))
    op.add_column(
        'contracts',
        sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
    )


def downgrade() -> None:
    op.drop_column('contracts', 'version')
    op.drop_column('contracts', 'content_hash')
