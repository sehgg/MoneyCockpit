"""Database connection management and migration runner."""

from __future__ import annotations

import sqlite3
from collections.abc import Generator
from pathlib import Path
from typing import Annotated

from fastapi import Depends

from moneycockpit.config import APP_DIR, DB_PATH

_MIGRATIONS_DIR = Path(__file__).parent / "migrations"


def get_db() -> Generator[sqlite3.Connection, None, None]:
    """Yield a database connection and commit or rollback on exit.

    Intended for use as a FastAPI dependency via ``Depends(get_db)``.

    Yields:
        An open SQLite connection with foreign keys enabled and
        row_factory set to sqlite3.Row.
    """
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


DbDep = Annotated[sqlite3.Connection, Depends(get_db)]
"""FastAPI dependency type alias for an injected database connection."""


def init_db() -> None:
    """Ensure the app directory and database exist, then run pending migrations."""
    APP_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        _run_migrations(conn)
    finally:
        conn.close()


def _run_migrations(conn: sqlite3.Connection) -> None:
    """Apply all pending SQL migrations in ascending version order.

    Migrations live in ``src/moneycockpit/migrations/`` as files named
    ``NNNN_<description>.sql`` (e.g. ``0001_initial.sql``).  The current
    schema version is stored in a ``_schema_version`` table.

    Args:
        conn: An open SQLite connection.
    """
    conn.execute("CREATE TABLE IF NOT EXISTS _schema_version (version INTEGER NOT NULL)")
    row = conn.execute("SELECT version FROM _schema_version").fetchone()
    if row is None:
        conn.execute("INSERT INTO _schema_version VALUES (0)")
        conn.commit()
        current_version = 0
    else:
        current_version = row[0]

    for sql_file in sorted(_MIGRATIONS_DIR.glob("*.sql")):
        version = int(sql_file.stem[:4])
        if version <= current_version:
            continue
        sql = sql_file.read_text(encoding="utf-8")
        for statement in sql.split(";"):
            statement = statement.strip()
            if statement:
                conn.execute(statement)
        conn.execute("UPDATE _schema_version SET version = ?", (version,))
        conn.commit()
