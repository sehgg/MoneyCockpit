# Feature: Transaction Splitting during CSV Import

## Overview

During the CSV import preview (Step 3), the user can split a single row into multiple individual transactions. Each split transaction receives its own amount, description, and category. The split transactions inherit the date, type (income/expense), and account from the original row.

This is useful when a bank statement contains a lump-sum entry that represents several distinct expenses — for example, a single supermarket payment that the user wants to distribute across categories like "Lebensmittel" and "Haushalt".

## User Flow

```
Preview table
    │
    ├── Normal row: [date] [amount] [type] [description] [category] [Aufteilen]
    │
    └── Click "Aufteilen"
            │
            ▼
    Split editor expands inline below the original row
            │
            ├── Shows original amount as reference (read-only)
            ├── Shows running total of all splits vs. original amount
            ├── Starts with 2 split lines; user can add or remove lines
            │
            │   Each split line:
            │       [amount]  [description]  [category]
            │
            ├── User fills in split lines
            ├── Real-time validation: sum of splits must equal original amount
            │
            └── Click "Bestätigen"
                    │
                    ▼
            Original row is replaced in preview by N individual rows
            Each row is editable like any other preview row
            A "Aufteilen rückgängig" action allows restoring the original row
```

## Split Editor Behaviour

### Opening the editor
- Each non-excluded row in the preview has an **"Aufteilen"** button.
- Clicking it expands an inline split editor directly below (or in place of) the original row.
- The original row values are preserved as reference.

### Editor layout
| Field | Editable | Default value |
|---|---|---|
| Amount | yes | (empty – user fills in) |
| Description | yes | Original description |
| Category | yes | Original category |
| Date | no | Inherited from original row |
| Type | no | Inherited from original row |

### Amount validation
- A running total is shown prominently: **"Σ X,XX € / Y,YY €"** where Y,YY is the original amount.
- The total turns green when the sum matches the original amount exactly.
- The total turns red when the sum is over or under.
- The **"Bestätigen"** button is disabled until the sum matches exactly.

### Adding and removing split lines
- The editor opens with **2 split lines** by default.
- The user can add more lines via an **"+ Zeile hinzufügen"** button.
- Each line except the last can be removed via a trash icon.
- At least 2 split lines must remain (splitting into 1 is equivalent to no split).

### Confirming the split
- Clicking **"Bestätigen"** replaces the original row in the preview table with N individual rows.
- Each split row is shown as a standard editable preview row.
- A **"Aufteilen rückgängig"** action (or "Zusammenführen" indicator) is shown to allow reverting to the original single row.
- Split rows are visually grouped (e.g. a shared left border or icon) so the user can see they originated from the same CSV entry.

### Reverting a split
- Clicking the revert action removes all split rows and restores the original single row with its original values.

## Behaviour at Import Confirmation

Split rows are treated as ordinary rows during import confirmation:
- They participate in duplicate detection individually (each split is matched against existing transactions independently).
- They can be individually excluded via checkbox.
- Each non-excluded, non-duplicate split row is inserted as a separate transaction.
- The original CSV row does not appear in the database — only the individual splits do.

## Constraints

| Constraint | Rule |
|---|---|
| Sum of split amounts | Must equal original row amount exactly |
| Minimum splits | 2 |
| Maximum splits | No hard limit (practical UI limit ~10) |
| Date | Locked to original row date |
| Type (income/expense) | Locked to original row type |
| Account | Same as the rest of the import |

## Implementation Notes

### Client-side only
Splitting is handled entirely in JavaScript within the preview page. The server receives a flat list of rows (the same parallel arrays as today: `row_date[]`, `row_amount[]`, etc.). When splits are confirmed in the editor, the original row's form inputs are replaced by N sets of form inputs. No new server endpoint or server-side data model is needed.

### Row origin tracking
Hidden inputs `row_is_split[]` (boolean) and `row_split_group[]` (index of the original row) can optionally be included in the form for server-side logging or auditing. These are not required for correct import behaviour.

### Duplicate detection scope
Each split transaction is checked for duplicates individually, using its own date and amount (description is intentionally not part of the check — see the parent [csv-import.md](csv-import.md)). Two splits with identical date and amount may both be flagged if matching transactions exist.

## UI Text (German)

| Element | Text |
|---|---|
| Split action button | Aufteilen |
| Add split line | + Zeile hinzufügen |
| Confirm split | Bestätigen |
| Revert split | Aufteilen rückgängig |
| Running total label | Σ |
| Validation error (over) | Betrag überschritten |
| Validation error (under) | Betrag noch nicht verteilt |
| Split row group indicator | Aufgeteilt |

## Related Files

| Type | Path |
|---|---|
| Feature doc (CSV Import base) | `docs/features/csv-import.md` |
| Preview template | `src/moneycockpit/templates/csv_import/preview.html` |
| Confirm route | `src/moneycockpit/routers/csv_import.py` |
| Import service | `src/moneycockpit/services/csv_import.py` |
