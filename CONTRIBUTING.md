# Contributing

Thanks for considering a contribution. This file collects the conventions you'll need to know before sending a pull request.

If anything here is unclear, open an issue and ask before writing code — the maintainers prefer a 5-minute clarifying exchange to a 5-day rewrite.

## Setup

```bash
git clone <fork-url> moneycockpit
cd moneycockpit

python3.11 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Confirm everything works
pytest -v
ruff check .
```

## Before you write code

1. **Read** [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — it explains the layering and where each kind of code lives.
2. **Skim** the relevant feature doc under [`docs/features/`](docs/features/) so you understand the existing behaviour you're about to change.
3. **Check** [`TODO.md`](TODO.md) — your idea may already be tracked.

If your change is non-trivial (a new feature, a schema change, an architectural rethink), open an issue first to align on the approach.

## Coding rules

The project's coding rules live in [`.claude/rules/`](.claude/rules/) and apply to humans equally:

- [`coding-python.md`](.claude/rules/coding-python.md) — Python style: full type hints, Google-style docstrings on public functions, explicit imports.
- [`git-conventions.md`](.claude/rules/git-conventions.md) — commit message format and discipline.
- [`clarification-rule.md`](.claude/rules/clarification-rule.md) — ask before assuming.

In short:

| Rule | Why |
|---|---|
| Type hints on every function | Catches bugs the test suite won't, makes the layering self-documenting. |
| Docstrings on public functions, Google style | Enables IDE help and keeps invariants visible at the call site. |
| No star imports, grouped imports (stdlib / third-party / local) | Avoids name collisions and makes module dependencies obvious. |
| English in code, German in UI text | The project is bilingual by design — see `CLAUDE.md`. |
| One logical change per commit | Easier to review, revert, and bisect. |

## Layering

The hard rule (see [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)):

- `routers/` may import `services/`, `models/`, `templates/`. **Never** put SQL in a router.
- `services/` may import `models/`, `sqlite3`, stdlib. **Never** import FastAPI from a service.
- `models/` is leaf-level and imports nothing app-specific.

If a change requires a router to "just run a quick query", you've found a missing service function — extract it.

## Database changes

- Migrations are forward-only. Drop a `NNNN_short_name.sql` into `src/moneycockpit/migrations/` with `NNNN` one greater than the current highest.
- Never edit a previously committed migration. If you need to fix a mistake, write a new migration that corrects it.
- Update [`docs/schema/schema.md`](docs/schema/schema.md) in the same PR.
- All foreign keys must declare an explicit `ON DELETE` policy.

## Tests

- Every new service function gets at least one test in `tests/test_<module>.py`.
- Use the `conn` fixture for service tests and the `client` fixture for router/integration tests. See [`tests/conftest.py`](tests/conftest.py).
- Tests run against in-memory SQLite — they must not depend on the user's real `~/.moneycockpit/MoneyCockpit.db`.
- Use `tests.conftest.insert_tx` when you need raw transactions inserted with specific dates/amounts.

## Pre-commit checklist

```bash
ruff check . --fix && ruff format .
pytest -v
```

If you touched the UI, run `python -m moneycockpit` and click through the affected pages. CI cannot catch broken HTMX swaps or chart rendering.

## Commit messages

Follow the conventional format (see [`.claude/rules/git-conventions.md`](.claude/rules/git-conventions.md)):

```
<type>(<scope>): <short imperative description>

<optional body explaining *why*>
```

| Type     | When                                    |
|----------|-----------------------------------------|
| feat     | new user-visible behaviour              |
| fix      | bug fix                                 |
| refactor | no behaviour change                     |
| test     | tests only                              |
| docs     | docs only                               |
| chore    | build/deps/config, no production code   |

Scopes: `accounts`, `categories`, `transactions`, `recurring`, `budgets`, `dashboard`, `csv`, `frontend`, `db`, `api`, `config`, `ui`.

Subject line max 72 characters, imperative mood ("add" not "added").

Example:

```
feat(transactions): add convert-to-recurring action in edit modal

Promotes a single transaction into a recurring template and sets the
source row's recurring_id so the dashboard projection treats it as the
first realised occurrence.
```

## Pull requests

- Branch from `main`: `feat/<scope>-<short-description>` or `fix/<scope>-<short-description>`.
- Keep PRs focused — one logical change.
- Reference any related issue or `TODO.md` ID (`BUG-001`, `FEAT-002`, …) in the description.
- The PR description should explain the *why*, not the *what* — the diff covers the what.

## Reporting bugs

Open an issue with:

- The behaviour you saw and the behaviour you expected
- Steps to reproduce, ideally minimal
- Your Python version and macOS version
- Anything from the terminal where `python -m moneycockpit` is running

Do **not** attach your real `~/.moneycockpit/MoneyCockpit.db` — anonymise data first or describe the data shape instead.
