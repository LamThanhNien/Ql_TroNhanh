"""
Database connection and runtime verification for the IoT service.

The service requires a PostgreSQL database with the TimescaleDB extension.
Schema bootstrap is handled through Alembic migrations; startup only verifies
that the database is reachable and the expected Timescale objects exist.
"""

from contextlib import contextmanager
from dataclasses import dataclass
import os

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker


REQUIRED_HYPERTABLE = "sensor_data"
REQUIRED_TABLES = ("sensor_data", "device_cumulative")
REQUIRED_VIEWS = ("sensor_hourly", "sensor_daily")


_DB_URL = None
_engine = None
_Session = None


@dataclass(frozen=True)
class DatabaseCapabilityStatus:
    ok: bool
    reason: str
    dialect: str
    extensions: tuple[str, ...] = ()
    hypertables: tuple[str, ...] = ()


@dataclass(frozen=True)
class DatabaseSchemaStatus:
    ok: bool
    reason: str
    tables: tuple[str, ...] = ()
    views: tuple[str, ...] = ()


def build_database_url(env_url: str) -> str:
    url = (env_url or "").strip()
    if not url:
        raise RuntimeError("DATABASE_URL is required for the IoT service")
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql+psycopg2://", 1)
    elif url.startswith("postgresql://") and "postgresql+psycopg2://" not in url:
        url = url.replace("postgresql://", "postgresql+psycopg2://", 1)

    parsed = make_url(url)
    if parsed.get_backend_name() != "postgresql":
        raise RuntimeError("IoT service requires a PostgreSQL DATABASE_URL")
    return url


def get_database_url() -> str:
    global _DB_URL
    if _DB_URL is None:
        _DB_URL = build_database_url(os.getenv("DATABASE_URL", ""))
    return _DB_URL


def _redact_url(url: str | None) -> str:
    if not url:
        return "<missing>"
    try:
        parsed = make_url(url)
        if parsed.password:
            parsed = parsed.set(password="***")
        return str(parsed)
    except Exception:
        return url


def _get_engine():
    global _engine
    if _engine is None:
        _engine = create_engine(
            get_database_url(),
            pool_pre_ping=True,
            echo=False,
            future=True,
        )
    return _engine


def check_database_capabilities(
    dialect: str,
    extensions: list[str] | tuple[str, ...],
    hypertables: list[str] | tuple[str, ...] | None = None,
    required_hypertable: str = REQUIRED_HYPERTABLE,
) -> DatabaseCapabilityStatus:
    ext_names = tuple(sorted({str(ext).lower() for ext in extensions}))
    hypertable_names = tuple(sorted({str(name) for name in hypertables or ()}))

    if dialect != "postgresql":
        return DatabaseCapabilityStatus(
            ok=False,
            reason="PostgreSQL is required for the IoT service",
            dialect=dialect,
            extensions=ext_names,
            hypertables=hypertable_names,
        )
    if "timescaledb" not in ext_names:
        return DatabaseCapabilityStatus(
            ok=False,
            reason="timescaledb extension is required",
            dialect=dialect,
            extensions=ext_names,
            hypertables=hypertable_names,
        )
    if required_hypertable and required_hypertable not in hypertable_names:
        return DatabaseCapabilityStatus(
            ok=False,
            reason=f"{required_hypertable} hypertable is missing",
            dialect=dialect,
            extensions=ext_names,
            hypertables=hypertable_names,
        )
    return DatabaseCapabilityStatus(
        ok=True,
        reason="ok",
        dialect=dialect,
        extensions=ext_names,
        hypertables=hypertable_names,
    )


def inspect_database_capabilities(engine=None) -> DatabaseCapabilityStatus:
    engine = engine or _get_engine()
    with engine.connect() as conn:
        extensions = tuple(
            conn.execute(text("SELECT extname FROM pg_extension ORDER BY extname")).scalars().all()
        )
        extension_names = {ext.lower() for ext in extensions}
        hypertables = ()
        if "timescaledb" in extension_names:
            hypertables = tuple(
                conn.execute(
                    text(
                        "SELECT hypertable_name "
                        "FROM timescaledb_information.hypertables "
                        "ORDER BY hypertable_name"
                    )
                ).scalars().all()
            )
    return check_database_capabilities(
        dialect=engine.dialect.name,
        extensions=extensions,
        hypertables=hypertables,
    )


def inspect_schema_state(engine=None) -> DatabaseSchemaStatus:
    engine = engine or _get_engine()
    with engine.connect() as conn:
        tables = tuple(
            conn.execute(
                text(
                    "SELECT tablename "
                    "FROM pg_tables "
                    "WHERE schemaname = 'public' "
                    "ORDER BY tablename"
                )
            ).scalars().all()
        )
        views = tuple(
            conn.execute(
                text(
                    "SELECT view_name FROM ("
                    "  SELECT viewname AS view_name FROM pg_views WHERE schemaname = 'public' "
                    "  UNION "
                    "  SELECT matviewname AS view_name FROM pg_matviews WHERE schemaname = 'public'"
                    ") AS public_views "
                    "ORDER BY view_name"
                )
            ).scalars().all()
        )

    missing_tables = [name for name in REQUIRED_TABLES if name not in tables]
    if missing_tables:
        return DatabaseSchemaStatus(
            ok=False,
            reason=f"Missing required tables: {', '.join(missing_tables)}",
            tables=tables,
            views=views,
        )

    missing_views = [name for name in REQUIRED_VIEWS if name not in views]
    if missing_views:
        return DatabaseSchemaStatus(
            ok=False,
            reason=f"Missing required rollups: {', '.join(missing_views)}",
            tables=tables,
            views=views,
        )

    return DatabaseSchemaStatus(ok=True, reason="ok", tables=tables, views=views)


def init_db():
    engine = _get_engine()
    capability_status = inspect_database_capabilities(engine)
    if not capability_status.ok:
        raise RuntimeError(capability_status.reason)

    schema_status = inspect_schema_state(engine)
    if not schema_status.ok:
        raise RuntimeError(f"{schema_status.reason}. Run 'alembic upgrade head' first.")

    print(f"[DB] TimescaleDB ready at: {_redact_url(get_database_url())}")
    return {"capabilities": capability_status, "schema": schema_status}


def get_session():
    global _Session
    if _Session is None:
        _Session = sessionmaker(bind=_get_engine(), future=True)
    return _Session()


@contextmanager
def session_scope():
    session = get_session()
    try:
        yield session
    finally:
        session.close()
