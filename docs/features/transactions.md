# Feature: Transactions

## Overview

Transactions are the core data of MoneyCockpit. Each transaction records an income, expense, or account transfer event, linked to an account and optionally to a category.

## Data Model

| Field | Type | Description |
|---|---|---|
| `id` | integer | Primary key |
| `account_id` | integer (FK) | The source account (all types) |
| `to_account_id` | integer (FK, nullable) | Target account — only set for transfers |
| `category_id` | integer (FK, nullable) | Optional category (not used for transfers) |
| `type` | `income` \| `expense` \| `transfer` | Direction of the money flow |
| `amount` | real | Positive monetary value in EUR |
| `date` | text (ISO 8601) | Transaction date, e.g. `2026-03-15` |
| `description` | text (nullable) | Free-text note |
| `created_at` | text | Row creation timestamp |

### Transfer type

A transfer (`type = 'transfer'`) moves money between two of the user's own accounts. It carries a mandatory `to_account_id` (target account) and no category. Transfers are excluded from all expense aggregations in the Dashboard (KPI cards, category chart, account chart) because they do not represent actual spending. Both the source and target account balances are updated correctly in the balance timeline chart.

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
  - **Type** — "Einnahmen" / "Ausgaben" / "Umbuchungen"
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

### Convert to recurring
- Any transaction can be promoted into a recurring template via a "Wiederkehrend machen" action.
- A modal pre-fills name, type, amount, account, and category from the source transaction. The user picks the recurrence interval and start/end dates.
- On submit, the recurring template is created and the source transaction's `recurring_id` is set to point at it — the source counts as the first realised occurrence and the dashboard projection starts at the next interval. See [`recurring-transactions.md`](recurring-transactions.md) for details.

## Amount Display

Amounts are formatted in German locale: decimal comma, thousands separator, two decimal places, followed by `€`. The sign prefix indicates the transaction type:

| Type | Prefix | Colour |
|---|---|---|
| income | `+` | green |
| expense | `−` | red |
| transfer | `⇄` | indigo |

Example: `+2.800,00 €` / `−120,50 €` / `⇄ 500,00 €`

For transfers the account column shows `Quellkonto → Zielkonto`.

## UI Behaviour (HTMX)

| Action | HTMX pattern |
|---|---|
| Open create form | `hx-get /transactions/new` → `#form-slot innerHTML` |
| Create transaction | `hx-post /transactions` → new `<tr>` prepended to table body; OOB clears form slot |
| Open inline edit | `hx-get /transactions/{id}/edit` → `outerHTML` replaces `#transaction-{id}` with edit row |
| Save edit | `hx-put /transactions/{id}` + `hx-include="closest tr"` → updated display row replaces `#transaction-{id}` |
| Cancel edit | `hx-get /transactions/{id}` → original display row replaces `#transaction-{id}` |
| Delete | `hx-delete /transactions/{id}` → row removed |
| Convert to recurring | `hx-get /transactions/{id}/to-recurring` → modal; `hx-post` creates the template and links the row |
| Filter | Standard `GET /transactions?...` form submission (full page reload) |

## Related Files

| Type | Path |
|---|---|
| Model | `src/moneycockpit/models/transaction.py` |
| Service | `src/moneycockpit/services/transactions.py` |
| Router | `src/moneycockpit/routers/transactions.py` |
| Templates | `src/moneycockpit/templates/transactions/` |
| Tests | `tests/test_transactions.py` |
