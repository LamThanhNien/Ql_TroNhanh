"""add_invoice_signing — landlord_certificates table + bills signature columns + landlord tax_code

Revision ID: e1f2a3b4c5d6
Revises: c3d4e5f6a7b8
Create Date: 2026-05-03 09:00:00.000000

Adds e-invoice signing infra per Verify.md mục 2 (Nghị định 123/2020/NĐ-CP +
Thông tư 78/2021/TT-BTC). XML transmission to GDT is out of scope; only local
CA-signed XML storage + verification.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'e1f2a3b4c5d6'
down_revision: Union[str, None] = 'c3d4e5f6a7b8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # bills additions
    op.add_column('bills', sa.Column('signature_status', sa.Integer(), nullable=False, server_default='0'))
    op.add_column('bills', sa.Column('invoice_no', sa.String(length=20), nullable=True))
    op.add_column('bills', sa.Column('invoice_symbol', sa.String(length=20), nullable=True))
    op.add_column('bills', sa.Column('xml_content', sa.Text(), nullable=True))
    op.add_column('bills', sa.Column('xml_hash', sa.String(length=64), nullable=True))
    op.add_column('bills', sa.Column('signed_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('bills', sa.Column('signer_id', sa.Integer(), nullable=True))
    op.add_column('bills', sa.Column('signer_cert_serial', sa.String(length=64), nullable=True))
    op.add_column('bills', sa.Column('version', sa.Integer(), nullable=False, server_default='1'))
    op.create_unique_constraint(
        'uq_bills_invoice_symbol_no', 'bills', ['invoice_symbol', 'invoice_no']
    )

    # landlord_profiles: add tax_code (MST) — required by TT78 Phụ lục 1 (NBan/MST)
    op.add_column('landlord_profiles', sa.Column('tax_code', sa.String(length=20), nullable=True))
    op.add_column('landlord_profiles', sa.Column('invoice_symbol', sa.String(length=20), nullable=True))
    op.add_column('landlord_profiles', sa.Column('invoice_form', sa.String(length=10), nullable=True))

    # landlord_certificates table
    op.create_table(
        'landlord_certificates',
        sa.Column('cert_id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('account_id', sa.Integer(), sa.ForeignKey('accounts.account_id', ondelete='CASCADE'), nullable=False, unique=True),
        sa.Column('cert_path', sa.String(length=500), nullable=False),
        sa.Column('cert_password_encrypted', sa.Text(), nullable=False),
        sa.Column('cert_subject_dn', sa.String(length=500), nullable=True),
        sa.Column('cert_issuer_dn', sa.String(length=500), nullable=True),
        sa.Column('cert_serial', sa.String(length=64), nullable=True),
        sa.Column('cert_valid_from', sa.DateTime(timezone=True), nullable=True),
        sa.Column('cert_valid_to', sa.DateTime(timezone=True), nullable=True),
        sa.Column('uploaded_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table('landlord_certificates')
    op.drop_column('landlord_profiles', 'invoice_form')
    op.drop_column('landlord_profiles', 'invoice_symbol')
    op.drop_column('landlord_profiles', 'tax_code')

    op.drop_constraint('uq_bills_invoice_symbol_no', 'bills', type_='unique')
    op.drop_column('bills', 'version')
    op.drop_column('bills', 'signer_cert_serial')
    op.drop_column('bills', 'signer_id')
    op.drop_column('bills', 'signed_at')
    op.drop_column('bills', 'xml_hash')
    op.drop_column('bills', 'xml_content')
    op.drop_column('bills', 'invoice_symbol')
    op.drop_column('bills', 'invoice_no')
    op.drop_column('bills', 'signature_status')
