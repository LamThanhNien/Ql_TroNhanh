"""declaration metadata + first-declaration tracking

Revision ID: 9948400c82a8
Revises: 1bdfb067f867
Create Date: 2026-05-21 19:22:58.135269

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9948400c82a8'
down_revision: Union[str, None] = '1bdfb067f867'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # landlord_profiles: track first 01/CNKD filing
    op.add_column(
        "landlord_profiles",
        sa.Column("first_declaration_date", sa.Date(), nullable=True),
    )
    op.add_column(
        "landlord_profiles",
        sa.Column("first_declaration_no", sa.String(length=100), nullable=True),
    )

    # residence_declarations: CT01 form metadata (TT 66/2023/TT-BCA)
    op.add_column(
        "residence_declarations",
        sa.Column("target_authority", sa.String(length=255), nullable=True),
    )
    op.add_column(
        "residence_declarations",
        sa.Column("place_of_filing", sa.String(length=100), nullable=True),
    )
    op.add_column(
        "residence_declarations",
        sa.Column("declaration_date", sa.Date(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("residence_declarations", "declaration_date")
    op.drop_column("residence_declarations", "place_of_filing")
    op.drop_column("residence_declarations", "target_authority")
    op.drop_column("landlord_profiles", "first_declaration_no")
    op.drop_column("landlord_profiles", "first_declaration_date")
