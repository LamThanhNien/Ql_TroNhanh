"""multi-tenant reset — destructive: drop all entity tables + recreate from metadata

Revision ID: g1h2i3j4k5l6
Revises: f3a4b5c6d7e8
Create Date: 2026-05-20 16:00:00.000000

Per user decision: reset DB rather than backfill landlord_account_id on
existing rows. This migration drops all tenant-scoped tables and lets
the application recreate them from current SQLAlchemy metadata on next
startup (Base.metadata.create_all is invoked in app.main lifespan).

If you have data you care about, DO NOT run this. Use the seed_data.py
script to re-populate multi-landlord demo data after the migration.

For production deploys, write a separate non-destructive migration that:
  1. ALTER TABLE ... ADD COLUMN landlord_account_id INTEGER (nullable)
  2. UPDATE table SET landlord_account_id = <admin-chosen-landlord>
  3. ALTER TABLE ... ALTER COLUMN landlord_account_id SET NOT NULL
  4. Add composite unique constraints
"""
from typing import Sequence, Union

from alembic import op

revision: str = "g1h2i3j4k5l6"
down_revision: Union[str, None] = "f3a4b5c6d7e8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# Order matters for FK dependencies — drop children before parents.
TABLES_TO_DROP = [
    "bill_details",
    "payments",
    "bills",
    "contract_signatures",
    "contracts",
    "requests",
    "room_services",
    "room_images",
    "iot_device_room_map",
    "so_dien_nuoc",
    "rooms",
    "services",
    "residence_occupants",
    "residence_declarations",
    "onboarding_sessions",
    "notifications",
    "activity_logs",
    "landlord_certificates",
    "landlord_profiles",
    "system_config",
    "otp_verifications",
    "customers",
    # accounts last — many tables FK to it
    "accounts",
]


def upgrade() -> None:
    for table in TABLES_TO_DROP:
        op.execute(f"DROP TABLE IF EXISTS {table} CASCADE")


def downgrade() -> None:
    # Pre-multi-tenant schema cannot be reconstructed deterministically from
    # this migration alone. To roll back, run `alembic downgrade` to the
    # revision just before this one and let SQLAlchemy.create_all rebuild
    # the old schema from a checked-out commit prior to the multi-tenant
    # refactor.
    raise RuntimeError(
        "Cannot reverse multi-tenant reset automatically. "
        "Checkout commit before refactor and re-run create_all."
    )
