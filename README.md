# MoneyCockpit

> A local-first personal budget tracker for macOS. Tracks income, expenses, transfers, budgets, and recurring transactions across multiple accounts — entirely on your own machine. No cloud, no accounts, no telemetry.

**Status:** v1.0.0 · Python 3.11+ · single user · macOS · MIT licensed

---

## What it does

- **Track every euro** across multiple accounts (current account, credit card, cash) with categories, free-text descriptions, and transfers between your own accounts.
- **Plan ahead.** Recurring templates project future occurrences onto the dashboard balance line; budgets deduct unspent monthly limits from the projection so you see a worst-case path.
- **Import from any bank.** Upload a CSV, map columns once, and save the mapping as a profile for future imports. Duplicate detection prevents double-imports; a split editor breaks lump-sum entries into multiple categorised transactions.
- **Visualise.** A dashboard with KPI cards, balance line chart (per-account + overall + linear-regression trendline), expense breakdowns by category and account.
- **Stay in control.** Manual ZIP backups (raw `.db` + per-table CSVs) into a folder of your choice. Restore replaces the live database in one click.

## What it doesn't do

- No cloud sync, no account sign-up, no analytics — your data lives at `~/.moneycockpit/MoneyCockpit.db` and nowhere else.
- No native packaging (yet) — runs as a Python module that opens the UI in your browser.
- No multi-user mode — single user, no auth.

## Stack at a glance

| Layer              | Choice                                                                |
|--------------------|-----------------------------------------------------------------------|
| Backend            | FastAPI + Uvicorn                                                     |
| Persistence        | SQLite (stdlib `sqlite3`, raw SQL, custom migration runner)           |
| Frontend           | Server-rendered Jinja2 + HTMX (no SPA, no build pipeline)             |
| Styling            | Tailwind CSS via Play CDN                                             |
| Charts             | Chart.js 4 via CDN                                                    |
| Icons              | Lucide via CDN, with a user-editable in-DB set                        |
| Tests              | pytest (188 tests, in-memory SQLite, real `TestClient`)               |
| Lint / format      | ruff                                                                  |

See [`docs/decisions/`](docs/decisions/) for the full reasoning behind each choice.

## Requirements

- macOS (the backup folder picker uses `osascript`; everything else is portable)
- Python 3.11 or later
- An internet connection on first load (CDN assets)

## Install & run

```bash
# 1. Clone
git clone <your-fork-url> moneycockpit
cd moneycockpit

# 2. Create a virtual env and install (editable + dev extras)
python3.11 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# 3. Run
python -m moneycockpit
```

The app:

1. Creates `~/.moneycockpit/` if it doesn't exist
2. Applies any pending SQL migrations
3. Seeds default icons, accounts (Giro / Kreditkarte / Haushalt), and categories on first run
4. Starts Uvicorn on `127.0.0.1:8765`
5. Opens your default browser at `http://127.0.0.1:8765/dashboard`

To stop the server: `Ctrl-C` in the terminal.

## Project layout

```
src/moneycockpit/
├── __main__.py        # CLI entry — init DB, seed, open browser, start server
├── app.py             # FastAPI factory, mounts routers
├── config.py          # Paths, host, port (no env vars)
├── database.py        # get_db dependency + migration runner
├── seed.py            # Idempotent default-data seeding
├── migrations/        # Forward-only NNNN_*.sql files
├── models/            # @dataclass DTOs (no behaviour, no SQL)
├── services/          # Business logic + raw SQL
├── routers/           # FastAPI endpoints
├── templates/         # Jinja2 (full pages + HTMX partials)
└── static/            # app.js (charts), split.js (CSV split editor)

docs/                  # Architecture, schema reference, ADRs, per-feature specs
tests/                 # pytest suite, in-memory SQLite via fixtures
```

For the complete architectural picture, read [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Development

```bash
# Run the test suite
pytest -v

# Lint and auto-format
ruff check . --fix
ruff format .
```

Pre-commit checklist (also see [`.claude/rules/git-conventions.md`](.claude/rules/git-conventions.md)):

1. `ruff check . --fix && ruff format .`
2. `pytest -v`
3. Manual smoke test if you touched the UI.

### Adding a database migration

Drop a new `NNNN_short_name.sql` into `src/moneycockpit/migrations/`, with `NNNN` one greater than the current highest. The runner applies pending migrations atomically on startup and updates `_schema_version`. See [`docs/schema/schema.md`](docs/schema/schema.md) for the table reference.

### Adding a feature

The codebase is grouped per entity. A typical feature touches:

- `models/<entity>.py` — dataclass
- `services/<entity>.py` — CRUD + computations
- `routers/<entity>.py` — HTTP + HTMX
- `templates/<entity>/` — `index.html` + `partials/`
- `tests/test_<entity>.py`

Read [`CONTRIBUTING.md`](CONTRIBUTING.md) before opening a pull request.

## Where things live at runtime

```
~/.moneycockpit/
├── MoneyCockpit.db        # The only authoritative data file
├── MoneyCockpit.db-shm    # SQLite WAL shared memory (transient)
├── MoneyCockpit.db-wal    # SQLite write-ahead log (transient)
└── settings.json          # User settings (currently: backup folder path)
```

Backup ZIPs are written to a folder you configure under "Backup" in the app.

## Troubleshooting

- **Port already in use** — change `PORT` in `src/moneycockpit/config.py` or stop whatever else is using `8765`.
- **`PermissionError` writing to `~/.moneycockpit/`** — the folder lives in your home directory; ensure your user owns it.
- **Charts don't render** — check the browser console; charts depend on a CDN load of Chart.js, which requires internet on first launch.
- **Lost data?** Restore from the most recent ZIP backup (Backup → Wiederherstellen) — the SQLite Online Backup API replaces the live DB atomically.

## Documentation

- [`docs/`](docs/) — index of all developer documentation
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — start here
- [`docs/schema/schema.md`](docs/schema/schema.md) — table reference
- [`docs/decisions/`](docs/decisions/) — architecture decision records (ADRs)
- [`docs/features/`](docs/features/) — per-feature specifications

## Contributing

See [`CONTRIBUTING.md`](CONTRIBUTING.md). In short: branch from `main`, follow the conventional-commit format (`feat(scope): …`), keep ruff and pytest green, and avoid breaking existing migrations.

## License

MIT — see [`LICENSE`](LICENSE).
