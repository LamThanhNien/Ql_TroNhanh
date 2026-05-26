"""add_residence_declaration_and_tax_fields

Revision ID: a1b2c3d4e5f6
Revises: d77f6298023a
Create Date: 2026-04-24 10:00:00.000000

Adds:
- residence_declarations + residence_occupants (feature CT01)
- contracts.tax_mode (VN 2026 tax per-contract)
- bills.subtotal_amount + bills.vat_amount (pass-through VAT)
- system_config tax columns (threshold, rates, law reference)

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, None] = 'd77f6298023a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── residence_declarations ───────────────────────────────────────────────
    op.create_table(
        'residence_declarations',
        sa.Column('declaration_id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('room_id', sa.Integer(), nullable=False),
        sa.Column('contract_id', sa.Integer(), nullable=True),
        sa.Column('landlord_account_id', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='DRAFT'),
        sa.Column('submitted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('expires_at', sa.Date(), nullable=True),
        sa.Column('ct01_pdf_path', sa.String(length=512), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_date', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_date', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['room_id'], ['rooms.room_id'], ),
        sa.ForeignKeyConstraint(['contract_id'], ['contracts.contract_id'], ),
        sa.ForeignKeyConstraint(['landlord_account_id'], ['accounts.account_id'], ),
        sa.PrimaryKeyConstraint('declaration_id'),
    )
    op.create_index('ix_residence_declarations_room_id', 'residence_declarations', ['room_id'])

    op.create_table(
        'residence_occupants',
        sa.Column('occupant_id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('declaration_id', sa.Integer(), nullable=False),
        sa.Column('customer_id', sa.Integer(), nullable=False),
        sa.Column('relationship_to_host', sa.String(length=30), nullable=False, server_default='THUÊ'),
        sa.Column('already_registered_elsewhere', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('registration_confirmed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('confirmation_note', sa.Text(), nullable=True),
        sa.Column('created_date', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_date', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(
            ['declaration_id'], ['residence_declarations.declaration_id'],
            ondelete='CASCADE',
        ),
        sa.ForeignKeyConstraint(['customer_id'], ['customers.customer_id'], ),
        sa.PrimaryKeyConstraint('occupant_id'),
    )
    op.create_index('ix_residence_occupants_declaration_id', 'residence_occupants', ['declaration_id'])

    # ── contracts.tax_mode ──────────────────────────────────────────────────
    op.add_column(
        'contracts',
        sa.Column('tax_mode', sa.String(length=30), nullable=False, server_default='LANDLORD_BEARS'),
    )

    # ── bills.subtotal_amount + vat_amount ─────────────────────────────────
    op.add_column('bills', sa.Column('subtotal_amount', sa.Float(), nullable=False, server_default='0'))
    op.add_column('bills', sa.Column('vat_amount', sa.Float(), nullable=False, server_default='0'))

    # ── system_config tax fields ───────────────────────────────────────────
    op.add_column(
        'system_config',
        sa.Column('tax_threshold_vnd', sa.BigInteger(), nullable=False, server_default='500000000'),
    )
    op.add_column(
        'system_config',
        sa.Column('tax_vat_rate', sa.Float(), nullable=False, server_default='0.05'),
    )
    op.add_column(
        'system_config',
        sa.Column('tax_pit_rate', sa.Float(), nullable=False, server_default='0.05'),
    )
    op.add_column(
        'system_config',
        sa.Column(
            'tax_law_reference', sa.String(length=255), nullable=True,
            server_default='Luật GTGT 48/2024 + Luật TNCN 2025 (01/01/2026)',
        ),
    )


def downgrade() -> None:
    op.drop_column('system_config', 'tax_law_reference')
    op.drop_column('system_config', 'tax_pit_rate')
    op.drop_column('system_config', 'tax_vat_rate')
    op.drop_column('system_config', 'tax_threshold_vnd')

    op.drop_column('bills', 'vat_amount')
    op.drop_column('bills', 'subtotal_amount')

    op.drop_column('contracts', 'tax_mode')

    op.drop_index('ix_residence_occupants_declaration_id', table_name='residence_occupants')
    op.drop_table('residence_occupants')
    op.drop_index('ix_residence_declarations_room_id', table_name='residence_declarations')
    op.drop_table('residence_declarations')
