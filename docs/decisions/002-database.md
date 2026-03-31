# ADR-002: Database — SQLite with a Custom Migration Runner

**Status:** Accepted  
**Date:** 2026-03-31

## Context

The app is local-first and single-user. The database lives at `~/.moneycockpit/MoneyCockpit.db`. We needed:

- A simple, zero-configuration database.
- Schema versioning so the schema can evolve without data loss.
- Minimal dependencies.

The obvious options were:

1. **SQLite + SQLAlchemy + Alembic** — the standard Python ORM + migration toolchain.
2. **SQLite + raw SQL + custom migration runner** — no ORM, bespoke versioning.

## Decision

Use **SQLite via Python's stdlib `sqlite3` module** with a **custom migration runner**.

Migrations are plain `.sql` files in `src/moneycockpit/migrations/`, named `NNNN_<description>.sql`. The current schema version is stored in a `_schema_version` table. On startup, the runner applies any `.sql` files whose version number exceeds the current version.

No SQLAlchemy, no Alembic.

## Rationale

**SQLAlchemy ORM** was rejected because it introduces significant abstraction overhead for a single-user app with a small, stable schema. Writing raw SQL is more transparent and easier to understand for a project of this size.

**Alembic** was rejected because it is tightly coupled to SQLAlchemy's connection model. Using Alembic without SQLAlchemy's engine requires non-trivial workarounds.

The **custom migration runner** is ~25 lines of Python, has no external dependencies, and is straightforward to understand and extend. Its only limitation — no automatic rollback — is acceptable given that migrations are forward-only and the database is local.

`PRAGMA foreign_keys = ON` is set on every connection to enforce referential integrity. `PRAGMA journal_mode = WAL` is set for better concurrent read performance (relevant if the user ever runs multiple browser tabs).

## Consequences

- Adding a new migration is as simple as creating a new `NNNN_*.sql` file.
- The schema is fully visible in plain SQL — no ORM abstraction layer to decode.
- Rollbacks must be written manually if ever needed.
- Switching to SQLAlchemy/Alembic in future would require replacing the `database.py` connection layer and re-expressing migrations.
