"""Shared pytest fixtures for all tests."""

from __future__ import annotations

import sqlite3

import pytest
from fastapi.testclient import TestClient

from moneycockpit.app import app
from moneycockpit.database import get_db, _run_migrations
from moneycockpit.seed import _seed_accounts, _seed_categories, _seed_icons


def _make_test_db() -> sqlite3.Connection:
    """Create an in-memory SQLite database with schema and seed data applied."""
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    _run_migrations(conn)
    _seed_icons(conn)
    _seed_accounts(conn)
    _seed_categories(conn)
    conn.commit()
    return conn


@pytest.fixture
def conn() -> sqlite3.Connection:
    """Yield a fresh in-memory database for each test."""
    db = _make_test_db()
    yield db
    db.close()


@pytest.fixture
def client(conn: sqlite3.Connection) -> TestClient:
    """Yield a TestClient whose get_db dependency uses the in-memory conn fixture."""

    def _override() -> sqlite3.Connection:
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    app.dependency_overrides[get_db] = _override
    with TestClient(app, raise_server_exceptions=True) as c:
        yield c
    app.dependency_overrides.clear()
