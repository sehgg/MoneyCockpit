# Feature: CSV Import

## Overview

Users can import financial data from any CSV file exported by their bank. The import process assigns all rows to a chosen account and lets the user map CSV columns to the required transaction fields. To avoid repeated manual configuration, the user can save a mapping as a named import profile and reuse it for future imports. Duplicate detection prevents already-imported rows from being inserted again.

## Import Flow

```
Upload CSV
    │
    ▼
Select Account  ──────────────────────────────┐
    │                                         │
    ▼                                         │ (profile selected)
Show all columns → User maps columns          │
    │              to transaction fields       │
    │◄─────────────────────────────────────────┘
    ▼
Preview mapped rows + duplicate check
    │
    ▼
Confirm import → Transactions created
```

### Step 1 – Upload & Account Selection

- The user uploads a CSV file and selects the target account.
- The account determines where all imported transactions are stored.
- Existing import profiles are shown as a selectable list. Selecting one skips Step 2 and goes directly to the preview.

### Step 2 – Column Mapping

- All columns found in the CSV are displayed.
- The user maps CSV columns to the required transaction fields:

| Transaction field | Required |
|---|---|
| `date` | yes |
| `amount` | yes |
| `type` (income / expense) | yes – either a dedicated column or derived from amount sign |
| `description` | no |
| `category` | no |

- Unmapped columns are ignored and not stored.
- The user can optionally save the mapping as a named **import profile** for future use.

### Step 3 – Preview, Editing & Duplicate Detection

- A preview table shows all rows that would be imported after mapping.
- Every field of every row is editable directly in the preview table: **date**, **amount**, **type** (income/expense), **description**, and **category**. This applies regardless of whether a corresponding column was mapped.
- All edits are applied before duplicate detection, so the check reflects the values that will actually be inserted.
- A row is considered a duplicate when an existing transaction on the same account matches on `date`, `amount`, and `description` (after edits have been applied).
- Duplicate rows are highlighted and excluded from import by default. The user can manually re-include them.

### Step 4 – Confirm Import

- The user confirms the import.
- All non-excluded rows are inserted as transactions on the selected account.
- A summary shows how many rows were imported and how many were skipped as duplicates.

## Import Profiles

A profile stores a reusable column mapping tied to a CSV structure (e.g. a specific bank's export format).

### Data Model

| Field | Type | Description |
|---|---|---|
| `id` | integer | Primary key |
| `name` | text | User-chosen display name (e.g. "ING Girokonto") |
| `date_column` | text | CSV column header for date |
| `date_format` | text | strptime format string, e.g. `%d.%m.%Y` |
| `amount_column` | text | CSV column header for amount |
| `amount_decimal_separator` | text | `,` or `.` |
| `type_column` | text (nullable) | CSV column for income/expense indicator; `NULL` means derive from amount sign |
| `type_income_value` | text (nullable) | Value in type column that means income, e.g. `"Gutschrift"` |
| `description_column` | text (nullable) | CSV column for description |
| `category_column` | text (nullable) | CSV column for category name |
| `csv_delimiter` | text | Field delimiter, default `;` |
| `csv_encoding` | text | File encoding, default `utf-8` |
| `created_at` | text | Row creation timestamp |

### Management

- Profiles are listed, created, edited, and deleted in the import UI.
- Deleting a profile does not affect previously imported transactions.

## Recurring Transaction Auto-Match

If a recurring transaction has been used before, the import remembers the CSV `description` it was matched against and applies it automatically next time:

- During preview, every row whose description exactly matches an entry in `recurring_transaction_rules` is auto-tagged with that template's `recurring_id`. The user can override the suggestion in the preview UI.
- On confirm, the imported transaction's `recurring_id` is set so the dashboard projection knows the occurrence has been realised. The (description → recurring_id) mapping is upserted, refreshing the rule for the next import.
- Auto-matched rows also inherit the recurring template's category if the CSV row has no explicit category override.
- See [`recurring-transactions.md`](recurring-transactions.md) for the projection logic that consumes this back-link.

## Duplicate Detection Rules

A row from the CSV is treated as a duplicate if an existing transaction on the same account matches on both:

1. `date` – exact match
2. `amount` – exact match (after parsing)

The `description` is **intentionally not part** of the duplicate check — manually edited descriptions on previously imported transactions would otherwise prevent detection.

Duplicates are skipped by default but can be re-included individually before confirming.

## UI Behaviour

The import is a multi-step wizard rendered server-side. Each step submits a form and renders the next step.

| Step | Route | Description |
|---|---|---|
| Upload | `GET /csv-import` | Shows upload form and profile list |
| Column mapping | `POST /csv-import/map` | Receives file + account, returns mapping form |
| Preview | `POST /csv-import/preview` | Receives mapping, returns preview table |
| Confirm | `POST /csv-import/confirm` | Executes import, returns summary |
| Save profile | `POST /csv-import/profiles` | Saves a mapping as a named profile |
| Delete profile | `DELETE /csv-import/profiles/{id}` | Removes a profile |

## Related Files

| Type | Path |
|---|---|
| Model | `src/moneycockpit/models/import_profile.py` |
| Service | `src/moneycockpit/services/csv_import.py` |
| Router | `src/moneycockpit/routers/csv_import.py` |
| Templates | `src/moneycockpit/templates/csv_import/` |
| Tests | `tests/test_csv_import.py` |
