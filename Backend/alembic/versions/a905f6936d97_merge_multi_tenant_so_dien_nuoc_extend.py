"""merge multi-tenant + so_dien_nuoc extend

Revision ID: a905f6936d97
Revises: f0a1b2c3d4e5, g1h2i3j4k5l6
Create Date: 2026-05-20 17:44:42.222887

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a905f6936d97'
down_revision: Union[str, None] = ('f0a1b2c3d4e5', 'g1h2i3j4k5l6')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
