# Architecture

A high-level walkthrough of the MoneyCockpit codebase: how the layers fit together, where each kind of code lives, and what conventions are in force. Read this once and the file paths in the rest of the docs become self-explanatory.

## Layers

```
                      ┌──────────────────────────────────────────┐
   Browser (HTMX) ───►│  Routers          (FastAPI endpoints)    │
                      │      ↓                                   │
                      │  Services         (pure business logic)  │
                      │      ↓                                   │
                      │  sqlite3 conn     (raw SQL + dataclasses)│
                      └──────────────────────────────────────────┘
                                          ↓
                                  ~/.moneycockpit/MoneyCockpit.db
```

The layering is strict and one-directional:

| Layer       | Imports from                | Imported by         | Owns                                              |
|-------------|-----------------------------|---------------------|---------------------------------------------------|
| `models/`   | nothing app-specific        | services, routers   | Plain `@dataclass` types — no behaviour, no SQL.  |
| `services/` | `models/`, `sqlite3`        | routers             | All SQL, business rules, math, projections.       |
| `routers/`  | `services/`, `templates/`   | `app.py`            | HTTP I/O, form parsing, HTMX response shaping.    |

Routers do **not** contain SQL. Services do **not** import FastAPI. Crossing those lines is the most reliable way to spot accidental coupling in code review.

## Module Map

```
src/moneycockpit/
├── __main__.py             # Entry: init_db, seed, open browser, run uvicorn
├── app.py                  # FastAPI app factory; mounts routers and /static
├── config.py               # APP_DIR, DB_PATH, HOST, PORT (no env vars)
├── database.py             # get_db dependency, DbDep type alias, migration runner
├── seed.py                 # Idempotent default-data seeding (icons, accounts, categories)
├── templating.py           # Single shared Jinja2Templates instance
│
├── migrations/             # 0001_initial.sql … 0005_recurring.sql (forward-only)
├── models/                 # @dataclass DTOs returned by services
├── services/               # One module per domain entity (CRUD + computations)
├── routers/                # One module per entity + dashboard + backup
│   └── _forms.py           # Tiny form-helper (int_or_none)
├── templates/              # Jinja2: <feature>/index.html + <feature>/partials/
└── static/                 # app.js (charts, scroll), split.js (CSV split editor)
```

### Why files are split this way

- **Per-entity grouping** beats per-layer grouping at this size: changes to "transactions" stay in `models/transaction.py`, `services/transactions.py`, `routers/transactions.py`, and `templates/transactions/`. You rarely need to open more than four files for a change.
- **Templates live next to nothing else** because Jinja's `directory=...` argument expects a single tree. Each feature gets its own subfolder with `index.html` (full page) and `partials/` (HTMX fragments).
- **`migrations/` is intentionally raw SQL** — see [ADR-002](decisions/002-database.md). Filename pattern: `NNNN_<short_name>.sql`, applied in numeric order. The current version is stored in the `_schema_version` table.

## Request Lifecycle

A typical HTMX request — say, "user submits the create-transaction form":

1. Browser sends `POST /transactions` with form data.
2. **Router** (`routers/transactions.py`) receives the form, calls `get_db()` via `Depends` → injected `sqlite3.Connection`.
3. **Service** (`services/transactions.py`) runs the `INSERT`, then re-fetches the row via `get_transaction()` and returns a `Transaction` dataclass.
4. Router renders `transactions/partials/row_oob.html` with the dataclass as context.
5. Response body is the `<tr>` HTML; HTMX swaps it into the table and the OOB block clears the form.
6. `get_db()` finalises: `commit()` on success, `rollback()` on exception, then `close()`.

Because every connection is request-scoped, there is no shared state between requests. Tests use the same connection lifecycle by overriding `get_db` with an in-memory database (see `tests/conftest.py`).

## HTMX Conventions

- **Full pages** render the base layout (`templates/base.html`) which provides the sidebar, the modal slot, and bootstraps Tailwind/HTMX/Lucide/Chart.js from CDNs.
- **Partials** (in `partials/`) render a single HTML fragment with no `<html>` envelope; they are returned in response to HTMX requests.
- **OOB swaps** clear the form slot or update sidebar counters in the same response that delivers the new row. Look for `hx-swap-oob` in `*_oob.html` partials.
- **Edit-in-place rows** use `outerHTML` swap on a `<tr id="...">` and toggle between display/edit forms. `_edit.html`/`row.html` partial pairs implement this.
- **Modals** are rendered into a single shared `#modal-content` div in `base.html`. JS in `base.html` handles open/close + Escape.

## Database Conventions

- All foreign keys declare an explicit `ON DELETE` policy. Defaults: `RESTRICT` for accounts (financial integrity), `SET NULL` for categories (see [ADR-006](decisions/006-category-deletion.md)), `CASCADE` for budget/recurring child rows.
- Every connection runs `PRAGMA foreign_keys = ON` and `PRAGMA journal_mode = WAL`. Both are set in `database.get_db()`.
- Date fields are stored as `TEXT` in ISO 8601 format (`YYYY-MM-DD`). Comparisons happen as string comparisons — safe because the format is lexicographically sortable.
- Amounts are stored as `REAL` and always positive; the sign is implied by `type` (`income` / `expense` / `transfer`).

See [`schema/schema.md`](schema/schema.md) for the full table-by-table reference.

## Testing

- Tests run against an **in-memory SQLite** built from the same migrations and seed helpers used by the real app — there is no separate test schema.
- The `conn` fixture returns a fresh in-memory database for every test (`tests/conftest.py`).
- The `client` fixture wraps `TestClient(app)` and overrides the `get_db` dependency to use the in-memory `conn`. Routers and services are tested through this fixture; no mocks.
- A `tests.conftest.insert_tx` helper bypasses the service layer for tests that need to seed transactions with specific dates/amounts/categories without invoking validations.

## Configuration

There are no environment variables. All configuration lives in `config.py`:

```python
APP_DIR  = Path.home() / ".moneycockpit"           # database + settings
DB_PATH  = APP_DIR / "MoneyCockpit.db"
HOST     = "127.0.0.1"
PORT     = 8765
```

Per-user runtime settings (currently only the backup folder path) are persisted in `~/.moneycockpit/settings.json` by `services/backup.py`.

## What's Intentionally Missing

- **No ORM.** Raw SQL through `sqlite3.Connection` with row factory `sqlite3.Row`. See [ADR-002](decisions/002-database.md).
- **No auth, no users, no sessions.** Single-user local app; the only protection is "the database file lives in the user's home directory".
- **No build pipeline for the frontend.** Tailwind / HTMX / Chart.js / Lucide are loaded from CDNs at runtime. See [ADR-001](decisions/001-tech-stack.md).
- **No background workers.** Recurring transactions are *projected* into future dates on dashboard render — they are not materialised as rows until the user explicitly creates them (e.g. via CSV import auto-match). See [`features/recurring-transactions.md`](features/recurring-transactions.md).
