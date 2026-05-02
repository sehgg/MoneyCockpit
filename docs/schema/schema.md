# Database Schema

The full reference of every table in `MoneyCockpit.db`. Migrations are forward-only and live in `src/moneycockpit/migrations/`.

## Conventions

- **Primary keys** are `INTEGER PRIMARY KEY AUTOINCREMENT`.
- **Dates** are stored as ISO 8601 `TEXT` (`YYYY-MM-DD`) so they sort lexicographically.
- **Timestamps** use `datetime('now')` as the default for `created_at`.
- **Amounts** are positive `REAL` values; sign comes from `type`.
- All foreign keys declare an explicit `ON DELETE` policy.
- `PRAGMA foreign_keys = ON` is set on every connection — FK constraints are enforced at runtime.

## Tables

### `_schema_version`
Internal migration bookkeeping. Single row, single column.

| Column   | Type    | Notes                |
|----------|---------|----------------------|
| version  | INTEGER | Last applied migration number (4-digit prefix of the `.sql` file). |

### `accounts`
A financial account the user wants to track (current account, credit card, cash envelope).

| Column      | Type    | Constraints                         |
|-------------|---------|-------------------------------------|
| id          | INTEGER | PK                                  |
| name        | TEXT    | NOT NULL, UNIQUE                    |
| created_at  | TEXT    | NOT NULL DEFAULT `datetime('now')`  |

Defaults seeded on first launch: `Giro`, `Kreditkarte`, `Haushalt`.

### `categories`
A user-defined classification for transactions, with icon and colour for visual identification.

| Column      | Type    | Constraints                         |
|-------------|---------|-------------------------------------|
| id          | INTEGER | PK                                  |
| name        | TEXT    | NOT NULL, UNIQUE                    |
| icon        | TEXT    | NOT NULL — Lucide icon name (soft reference to `icons.name`) |
| color       | TEXT    | NOT NULL — hex string, e.g. `#4CAF50` |
| created_at  | TEXT    | NOT NULL DEFAULT `datetime('now')`  |

### `icons`
The user-editable set of icons available in the category icon picker. See [ADR-004](../decisions/004-icon-system.md).

| Column   | Type    | Constraints                         |
|----------|---------|-------------------------------------|
| id       | INTEGER | PK                                  |
| name     | TEXT    | NOT NULL, UNIQUE — Lucide icon name |
| label    | TEXT    | NOT NULL — German display label     |

### `transactions`
The core data: every income, expense, or transfer event.

| Column          | Type    | Constraints                                                         |
|-----------------|---------|---------------------------------------------------------------------|
| id              | INTEGER | PK                                                                  |
| account_id      | INTEGER | NOT NULL, FK → `accounts(id)` **ON DELETE RESTRICT**                |
| to_account_id   | INTEGER | FK → `accounts(id)` **ON DELETE RESTRICT** — only set for transfers |
| category_id     | INTEGER | FK → `categories(id)` **ON DELETE SET NULL** (see [ADR-006](../decisions/006-category-deletion.md)) |
| recurring_id    | INTEGER | FK → `recurring_transactions(id)` **ON DELETE SET NULL** — link back to the template that generated this row |
| type            | TEXT    | NOT NULL CHECK in (`'income'`, `'expense'`, `'transfer'`)           |
| amount          | REAL    | NOT NULL CHECK > 0 (always positive; sign implied by `type`)        |
| date            | TEXT    | NOT NULL — ISO 8601                                                 |
| description     | TEXT    | nullable                                                            |
| created_at      | TEXT    | NOT NULL DEFAULT `datetime('now')`                                  |

**Notes:**
- `RESTRICT` on `account_id` is what causes the "Konto hat noch Transaktionen" error when the user tries to delete a non-empty account.
- `to_account_id` is non-null only for `type = 'transfer'`. The dashboard balance timeline interprets a transfer as a debit on `account_id` and a credit on `to_account_id`.
- `recurring_id` is set when a transaction was generated from (or matched against) a recurring template — used by the dashboard to skip projected occurrences that are already realised.

### `import_profiles`
Saved CSV column mappings for the import wizard. See [`features/csv-import.md`](../features/csv-import.md).

| Column                    | Type | Notes                                                |
|---------------------------|------|------------------------------------------------------|
| id                        | INTEGER PK |                                                |
| name                      | TEXT NOT NULL UNIQUE | User-chosen display name             |
| date_column               | TEXT NOT NULL | CSV header for the date field              |
| date_format               | TEXT NOT NULL | strptime format string                     |
| amount_column             | TEXT NOT NULL | CSV header for the amount field            |
| amount_decimal_separator  | TEXT NOT NULL DEFAULT `','` | `,` or `.`                   |
| type_column               | TEXT nullable | CSV header for income/expense; NULL = derive from sign |
| type_income_value         | TEXT nullable | Value in `type_column` that means income   |
| description_column        | TEXT nullable | CSV header for description                 |
| category_column           | TEXT nullable | CSV header for category name               |
| csv_delimiter             | TEXT NOT NULL | Field delimiter, usually `;`               |
| csv_encoding              | TEXT NOT NULL DEFAULT `'utf-8'` |                                  |
| created_at                | TEXT NOT NULL DEFAULT `datetime('now')` |                        |

### `budgets`
A named monthly spending limit covering one or more categories. See [`features/budgets.md`](../features/budgets.md).

| Column         | Type    | Constraints                          |
|----------------|---------|--------------------------------------|
| id             | INTEGER | PK                                   |
| name           | TEXT    | NOT NULL, UNIQUE                     |
| monthly_limit  | REAL    | NOT NULL CHECK > 0                   |
| created_at     | TEXT    | NOT NULL DEFAULT `datetime('now')`   |

### `budget_categories`
Many-to-many link between `budgets` and `categories`. Cascade-deletes on both sides.

| Column        | Type    | Constraints                                            |
|---------------|---------|--------------------------------------------------------|
| budget_id     | INTEGER | NOT NULL, FK → `budgets(id)` **ON DELETE CASCADE**     |
| category_id   | INTEGER | NOT NULL, FK → `categories(id)` **ON DELETE CASCADE**  |
| (composite PK on `budget_id, category_id`) |     |                                                        |

### `recurring_transactions`
Templates for repeating income/expense/transfer events. See [`features/recurring-transactions.md`](../features/recurring-transactions.md).

| Column          | Type    | Constraints                                                 |
|-----------------|---------|-------------------------------------------------------------|
| id              | INTEGER | PK                                                          |
| name            | TEXT    | NOT NULL                                                    |
| type            | TEXT    | NOT NULL CHECK in (`'income'`, `'expense'`, `'transfer'`)   |
| amount          | REAL    | NOT NULL CHECK > 0                                          |
| account_id      | INTEGER | NOT NULL, FK → `accounts(id)` **ON DELETE CASCADE**         |
| to_account_id   | INTEGER | FK → `accounts(id)` **ON DELETE SET NULL**                  |
| category_id     | INTEGER | FK → `categories(id)` **ON DELETE SET NULL**                |
| recurrence      | TEXT    | NOT NULL CHECK in (`'monthly'`, `'quarterly'`, `'yearly'`)  |
| next_date       | TEXT    | NOT NULL — base date for occurrence calculation             |
| start_date      | TEXT    | NOT NULL — first valid occurrence                           |
| end_date        | TEXT    | nullable — no occurrences after this date                   |
| created_at      | TEXT    | NOT NULL DEFAULT `datetime('now')`                          |

### `recurring_transaction_rules`
Description text → recurring template mappings. Used by the CSV import to auto-link bank entries to a recurring template based on the bank's description string.

| Column         | Type    | Constraints                                                                  |
|----------------|---------|------------------------------------------------------------------------------|
| id             | INTEGER | PK                                                                           |
| recurring_id   | INTEGER | NOT NULL, FK → `recurring_transactions(id)` **ON DELETE CASCADE**            |
| description    | TEXT    | NOT NULL, UNIQUE — the exact CSV description string that triggers the match  |
| created_at     | TEXT    | NOT NULL DEFAULT `datetime('now')`                                           |

## Entity-Relationship Overview

```
icons             accounts ◄──────────────────── transactions ───► categories
                        │ │                       (RESTRICT,        (SET NULL)
                        │ │                        SET NULL via
                        │ └─────────────► to_account_id)
                        │                                ▲
                        │                                │ (SET NULL)
                        │                                │
                        ▼                                │
              recurring_transactions ─────────────► (recurring_id)
                        │  (CASCADE on account)
                        │                            └► to_account_id (SET NULL)
                        │                            └► category_id  (SET NULL)
                        │
                        ▼
        recurring_transaction_rules           budgets ◄── budget_categories ──► categories
                  (CASCADE)                   (UNIQUE name)   (CASCADE both)

```

The arrow from `transactions.recurring_id` → `recurring_transactions.id` is the only "back-reference" — it lets the dashboard projection know which future occurrences have already been realised so they aren't double-counted.

## Migration Order

Migrations apply in numeric order; each file is committed atomically before the next is read.

| File                              | Brings in                                                                 |
|-----------------------------------|---------------------------------------------------------------------------|
| `0001_initial.sql`                | `icons`, `accounts`, `categories`, `transactions` (without `to_account_id` or `recurring_id`) |
| `0002_import_profiles.sql`        | `import_profiles`                                                         |
| `0003_transfer_type.sql`          | Recreates `transactions` with `to_account_id` + `'transfer'` in the CHECK |
| `0004_budgets.sql`                | `budgets`, `budget_categories`                                            |
| `0005_recurring.sql`              | `recurring_transactions`, `recurring_transaction_rules`, `transactions.recurring_id` |

To add a new migration: drop a `NNNN_short_name.sql` into `src/moneycockpit/migrations/` with `NNNN` one greater than the current highest. The file is split on `;` and each statement is executed in order. Avoid semicolons inside string literals — the splitter is naive on purpose.
