"""Seed an MQTT device credential.

Usage (inside the mqtt-broker container):
    python -m cli.seed_credential --device-id D001 --username esp32-d001 --password <pw>
"""
import argparse
import sys

from repository.mqtt_credential_repository import create, get_by_username

# Session pattern: database.db exposes session_scope() — a @contextmanager
# that yields a plain SQLAlchemy session and closes it on exit.
# get_session() also exists but returns a bare session with no auto-close.
# We use session_scope() to ensure proper cleanup.


def main():
    from database.db import session_scope

    p = argparse.ArgumentParser(
        description="Seed an MQTT device credential into the database."
    )
    p.add_argument("--device-id", required=True, help="Device ID (e.g. D001)")
    p.add_argument("--username", required=True, help="MQTT username (e.g. esp32-d001)")
    p.add_argument("--password", required=True, help="Plaintext password (will be hashed)")
    args = p.parse_args()

    with session_scope() as session:
        if get_by_username(session, args.username):
            print(f"error: username '{args.username}' already exists", file=sys.stderr)
            sys.exit(1)
        cred = create(session, args.device_id, args.username, args.password)
        print(f"created credential for device {cred.device_id} (username={cred.username})")


if __name__ == "__main__":
    main()
