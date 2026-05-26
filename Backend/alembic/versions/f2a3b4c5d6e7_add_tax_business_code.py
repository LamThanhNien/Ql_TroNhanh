"""add tax business code to system config

Revision ID: f2a3b4c5d6e7
Revises: e1f2a3b4c5d6
Create Date: 2026-05-09 09:45:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "f2a3b4c5d6e7"
down_revision: Union[str, None] = "e1f2a3b4c5d6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.add_column(
        "system_config",
        sa.Column("tax_business_code", sa.String(length=10), nullable=False, server_default="6810"),
    )
    op.add_column("system_config", sa.Column("tax_authority_name", sa.String(length=255), nullable=True))
    op.add_column("system_config", sa.Column("tax_authority_code", sa.String(length=50), nullable=True))
    op.add_column(
        "system_config",
        sa.Column("tax_declaration_kind", sa.String(length=20), nullable=False, server_default="FIRST"),
    )
    op.add_column("system_config", sa.Column("tax_declaration_supplement_no", sa.Integer(), nullable=True))
    op.add_column("system_config", sa.Column("tax_business_address", sa.String(length=500), nullable=True))
    op.add_column("system_config", sa.Column("tax_business_district", sa.String(length=100), nullable=True))
    op.add_column("system_config", sa.Column("tax_business_province", sa.String(length=100), nullable=True))
    op.execute(
        """
        UPDATE system_config
        SET tax_law_reference = 'TT18/2026/TT-BTC + TT40/2021/TT-BTC'
        WHERE tax_law_reference IS NULL
           OR tax_law_reference LIKE '%GTGT 48/2024%'
        """
    )

def downgrade() -> None:
    op.drop_column("system_config", "tax_business_province")
    op.drop_column("system_config", "tax_business_district")
    op.drop_column("system_config", "tax_business_address")
    op.drop_column("system_config", "tax_declaration_supplement_no")
    op.drop_column("system_config", "tax_declaration_kind")
    op.drop_column("system_config", "tax_authority_code")
    op.drop_column("system_config", "tax_authority_name")
    op.drop_column("system_config", "tax_business_code")
