# Feature: Transactions

## Overview

Transactions are the core data of MoneyCockpit. Each transaction records a single income or expense event, linked to an account and optionally to a category.

## Data Model

| Field | Type | Description |
|---|---|---|
| `id` | integer | Primary key |
| `account_id` | integer (FK) | The account this transaction belongs to |
| `category_id` | integer (FK, nullable) | Optional category |
| `type` | `income` \| `expense` | Direction of the money flow |
| `amount` | real | Positive monetary value in EUR |
| `date` | text (ISO 8601) | Transaction date, e.g. `2026-03-15` |
| `description` | text (nullable) | Free-text note |
| `created_at` | text | Row creation timestamp |

## Functionality

### Create
- The user clicks "Neue Transaktion" to load the form panel.
- Required fields: type, amount, date, account.
- Category and description are optional.
- Empty description strings are stored as `NULL`.

### Read
- The transactions page shows all transactions in a table, newest first.
- Each row displays: date, description, account name, category chip (icon + name in category colour), amount (green for income, red for expense), and action buttons.

### Filter
- The table can be filtered by any combination of:
  - **Account** — dropdown with all accounts
  - **Type** — "Einnahmen" / "Ausgaben"
  - **Date range** — from / to date pickers
- Filters are applied via a standard HTML `<form method="get">` — no JavaScript required.
- A "Zurücksetzen" link appears whenever any filter is active.

### Update
- Clicking the edit icon replaces the row in-place with an inline edit form, pre-filled with existing values.
- All fields can be changed: date, description, account, category, type, amount.
- "Speichern" saves and restores the display row. "Abbrechen" discards changes and restores the original row.

### Delete
- A browser confirmation dialog is shown.
- Deletion is always permitted; transactions have no dependents.

## Amount Display

Amounts are formatted in German locale: decimal comma, thousands separator, two decimal places, followed by `€`. The sign prefix (`+` / `−`) indicates income or expense.

Example: `+2.800,00 €` / `−120,50 €`

## UI Behaviour (HTMX)

| Action | HTMX pattern |
|---|---|
| Open create form | `hx-get /transactions/new` → `#form-slot innerHTML` |
| Create transaction | `hx-post /transactions` → new `<tr>` prepended to table body; OOB clears form slot |
| Open inline edit | `hx-get /transactions/{id}/edit` → `outerHTML` replaces `#transaction-{id}` with edit row |
| Save edit | `hx-put /transactions/{id}` + `hx-include="closest tr"` → updated display row replaces `#transaction-{id}` |
| Cancel edit | `hx-get /transactions/{id}` → original display row replaces `#transaction-{id}` |
| Delete | `hx-delete /transactions/{id}` → row removed |
| Filter | Standard `GET /transactions?...` form submission (full page reload) |

## Related Files

| Type | Path |
|---|---|
| Model | `src/moneycockpit/models/transaction.py` |
| Service | `src/moneycockpit/services/transactions.py` |
| Router | `src/moneycockpit/routers/transactions.py` |
| Templates | `src/moneycockpit/templates/transactions/` |
| Tests | `tests/test_transactions.py` |
