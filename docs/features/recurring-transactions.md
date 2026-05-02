# Feature: Recurring Transactions

## Overview

A recurring transaction is a **template** that describes a repeating income, expense, or transfer event (rent, salary, streaming subscription, monthly transfer to savings). Templates are not auto-materialised into actual transactions: they are *projected* into the future for dashboard charting, and *matched* against incoming CSV imports so a single click realises the next occurrence with the correct amount and category.

Combined with planned transactions (FEAT-003), this is what powers the dashboard's forward-looking balance line.

## Data Model

```
recurring_transactions
        │
        ├──► recurring_transaction_rules   (description → recurring_id, for CSV auto-match)
        │
        └──◄ transactions.recurring_id     (back-link from realised rows)
```

| Field            | Type | Notes                                                            |
|------------------|------|------------------------------------------------------------------|
| `id`             | int  | PK                                                               |
| `name`           | text | Display name (e.g. "Miete", "Spotify")                           |
| `type`           | text | `income` / `expense` / `transfer`                                |
| `amount`         | real | Expected amount, > 0                                             |
| `account_id`     | int  | Source account                                                   |
| `to_account_id`  | int  | Target account (transfers only)                                  |
| `category_id`    | int  | Optional category                                                |
| `recurrence`     | text | `monthly` / `quarterly` / `yearly`                               |
| `next_date`      | text | Base date used as the seed for occurrence calculation            |
| `start_date`     | text | First valid occurrence — earlier dates are not projected         |
| `end_date`       | text | Optional — no occurrences after this date                        |
| `created_at`     | text | Timestamp                                                        |

`transactions.recurring_id` is the back-reference: when a real transaction is created from a template (via CSV import or the "convert to recurring" action), it stores the template's id so the projection logic knows that occurrence is already realised.

## Recurrence Logic

Occurrences are computed in `services/recurring_transactions.py`:

- **Monthly** advances `d.day` to the same day in the next month, clamped to the last day of the target month if the day doesn't exist (e.g. 31 January → 28 February).
- **Quarterly** adds 3 months with the same clamping rule.
- **Yearly** adds 1 year. 29 February falls back to 28 February in non-leap years.

The "occurrence window" key (`_occurrence_window`) reduces every date to a coarse bucket — `2026-04` for monthly, `2026-Q2` for quarterly, `2026` for yearly — so a real transaction tagged with a `recurring_id` can be matched to the right projected occurrence even if the actual date differs from the projected one.

## Dashboard Projection

`services/recurring_transactions.py::get_projected_deltas()`:

1. Reads all active templates whose `[start_date, end_date]` overlaps the dashboard period.
2. For each template, walks `next_date` forward in `recurrence` steps to the first date `>= max(today+1, start_date, date_from)`.
3. Continues stepping until `date_to` (or `end_date`).
4. Skips any occurrence whose **window** is already represented by a real transaction with that template's `recurring_id`.

The result is a `dict[date, dict[account_id, delta]]` that the dashboard adds to the running per-account balance for every future day in the period. Income increments the source account; expenses decrement it; transfers debit the source and credit the target.

## CSV Auto-Match

When a CSV import preview is rendered, every row whose `description` exactly matches an entry in `recurring_transaction_rules` is auto-tagged with that rule's `recurring_id`. The user can override this in the preview UI. On import, two things happen:

- The transaction is inserted with `recurring_id` set, so it satisfies the future-occurrence check in `get_projected_deltas`.
- A `recurring_transaction_rules` upsert refreshes the (description → recurring_id) mapping for the next import.

This means: link a recurring transaction to a single CSV row once, and every future import with the same description string will be auto-matched.

## Convert Existing Transaction to Recurring

From the transactions list, the user can convert any single transaction into a recurring template. The router endpoint:

- `GET /transactions/{id}/to-recurring` — returns a modal pre-filled from the source transaction.
- `POST /transactions/{id}/to-recurring` — creates the recurring template, sets `transactions.recurring_id` on the source row.

This makes the source transaction count as the "first realised occurrence", so the projection starts at the next interval.

## UI Behaviour (HTMX)

| Action               | HTMX pattern                                                              |
|----------------------|---------------------------------------------------------------------------|
| Open create form     | `hx-get /recurring-transactions/new` → `#form-slot innerHTML`             |
| Create               | `hx-post /recurring-transactions` → new row prepended; OOB clears form    |
| Open edit form       | `hx-get /recurring-transactions/{id}/edit` → `#form-slot innerHTML`       |
| Save edit            | `hx-put /recurring-transactions/{id}` → row replaced (OOB)                |
| Delete               | `hx-delete /recurring-transactions/{id}` → row removed                    |
| Convert from tx      | `hx-get /transactions/{id}/to-recurring` → modal; `hx-post` to create     |

## Constraints

- `amount > 0`.
- `recurrence ∈ {monthly, quarterly, yearly}` enforced via SQL CHECK.
- Deleting an account cascades and removes recurring templates that reference it (`ON DELETE CASCADE` on `account_id`). To-account references are softer (`SET NULL`).
- Deleting a category nulls the `category_id` on the template (consistent with the transactions rule).
- The `recurring_transaction_rules.description` column is unique — a description string can only point to one template at a time. Re-assigning a description to a new template overwrites the old rule.

## Related Files

| Type      | Path                                                            |
|-----------|-----------------------------------------------------------------|
| Model     | `src/moneycockpit/models/recurring_transaction.py`              |
| Service   | `src/moneycockpit/services/recurring_transactions.py`           |
| Router    | `src/moneycockpit/routers/recurring_transactions.py`            |
| Templates | `src/moneycockpit/templates/recurring_transactions/`            |
| Migration | `src/moneycockpit/migrations/0005_recurring.sql`                |
