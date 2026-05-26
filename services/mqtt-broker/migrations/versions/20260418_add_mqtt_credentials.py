"""add mqtt_credentials

Revision ID: 20260418mqtt
Revises: 20260413_01
Create Date: 2026-04-18
"""
from alembic import op
import sqlalchemy as sa


revision = "20260418mqtt"
down_revision = "20260413_01"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "mqtt_credentials",
        sa.Column("device_id", sa.String(), primary_key=True),
        sa.Column("username", sa.String(), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_mqtt_credentials_username", "mqtt_credentials", ["username"], unique=True)


def downgrade():
    op.drop_index("ix_mqtt_credentials_username", table_name="mqtt_credentials")
    op.drop_table("mqtt_credentials")
