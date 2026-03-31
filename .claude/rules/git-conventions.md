# Git Conventions

> Rule file for Claude Code – load before every commit.

## Commit Message Format

```
<type>(<scope>): <short description>

<optional body>
```

- Subject line: max 72 characters, imperative mood ("add", not "added").
- Body: explain *why*, not *what* – the diff shows what changed.
- Blank line between subject and body.

## Types

| Type         | When to use                                              |
|--------------|----------------------------------------------------------|
| `feat`       | New feature or user-visible behaviour                    |
| `fix`        | Bug fix                                                  |
| `refactor`   | Code change that neither fixes a bug nor adds a feature  |
| `test`       | Adding or updating tests                                 |
| `docs`       | Documentation only                                       |
| `style`      | Formatting, linting fixes – no logic change              |
| `chore`      | Build, deps, config – no production code change          |

## Scopes

`accounts` · `categories` · `transactions` · `recurring` · `budgets` · `dashboard` · `csv` · `frontend` · `db` · `api` · `config` · `ui`

## Examples

```
feat(transactions): add endpoint for filtering by date range

fix(budgets): correct monthly limit calculation for partial months

test(accounts): add edge case tests for account deletion with transactions

docs(api): document CSV import endpoint parameters

refactor(dashboard): extract aggregation logic into service layer

chore(deps): update fastapi to 0.115
```

## Commit Discipline

- Commit after every **completed, working unit of change** – not after every file save.
- Every commit must leave the app in a **runnable state**.
- One logical change per commit – don't bundle unrelated fixes.
- Run the full checklist before committing:
  1. `ruff check . --fix && ruff format .`
  2. `pytest -v`
  3. Manual smoke test if UI was changed.

## Branches (when used)

- `main` – always stable and runnable.
- Feature branches: `feat/<scope>-<short-description>` → e.g. `feat/transactions-date-filter`
- Fix branches: `fix/<scope>-<short-description>` → e.g. `fix/budgets-partial-month`