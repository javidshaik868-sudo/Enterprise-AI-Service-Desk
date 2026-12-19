from __future__ import annotations

import logging
import os
from pathlib import Path
from contextlib import contextmanager
from typing import Iterator

import psycopg
from psycopg_pool import ConnectionPool, PoolTimeout
from psycopg.rows import dict_row


LOGGER = logging.getLogger(__name__)
MIGRATIONS_DIRECTORY = Path(__file__).with_name("migrations")
_POOL: ConnectionPool | None = None


def connect(database_url: str | None = None) -> psycopg.Connection:
    connection_string = database_url or os.environ.get("DATABASE_URL")
    if not connection_string:
        raise RuntimeError("Set DATABASE_URL before connecting to PostgreSQL.")
    return psycopg.connect(
        connection_string,
        connect_timeout=5,
        application_name="enterprise-ai-copilot",
        row_factory=dict_row,
    )


def open_pool() -> None:
    global _POOL
    if _POOL is not None:
        return

    connection_string = os.environ.get("DATABASE_URL")
    if not connection_string:
        raise RuntimeError("Set DATABASE_URL before opening the connection pool.")
    pool_size = int(os.environ.get("DB_POOL_MAX_SIZE", "10"))
    if pool_size < 1:
        raise ValueError("DB_POOL_MAX_SIZE must be at least 1.")

    _POOL = ConnectionPool(
        conninfo=connection_string,
        min_size=1,
        max_size=pool_size,
        kwargs={
            "connect_timeout": 5,
            "application_name": "enterprise-ai-copilot",
            "row_factory": dict_row,
        },
        open=False,
    )
    try:
        _POOL.open(wait=True, timeout=10)
    except (PoolTimeout, psycopg.Error):
        _POOL.close()
        _POOL = None
        raise


def close_pool() -> None:
    global _POOL
    if _POOL is not None:
        _POOL.close()
        _POOL = None


@contextmanager
def database_connection() -> Iterator[psycopg.Connection]:
    if _POOL is not None:
        try:
            with _POOL.connection(timeout=10) as connection:
                yield connection
        except PoolTimeout as error:
            raise RuntimeError(
                "The database connection pool is at capacity."
            ) from error
        return
    with connect() as connection:
        yield connection


def run_migrations() -> None:
    migrations = sorted(MIGRATIONS_DIRECTORY.glob("[0-9]*.sql"))
    if not migrations:
        raise RuntimeError(f"No database migrations found in {MIGRATIONS_DIRECTORY}.")

    with connect() as connection:
        connection.execute("SELECT pg_advisory_xact_lock(734109204)")
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version TEXT PRIMARY KEY,
                applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
            """
        )
        applied = {
            row["version"]
            for row in connection.execute(
                "SELECT version FROM schema_migrations"
            ).fetchall()
        }

        for migration in migrations:
            version = migration.stem
            if version in applied:
                continue

            LOGGER.info("Applying database migration %s", version)
            for statement in migration.read_text(encoding="utf-8").split(";"):
                if statement.strip():
                    connection.execute(statement)
            connection.execute(
                "INSERT INTO schema_migrations (version) VALUES (%s)",
                (version,),
            )
