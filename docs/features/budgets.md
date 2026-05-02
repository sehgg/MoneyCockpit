# Feature: Budgets

## Overview

A budget is a named monthly spending limit covering one or more categories. The dashboard shows progress against each budget for the currently selected period and uses any **remaining** budget to project the overall balance forward — so the user sees how their balance would evolve if every budget is fully spent.

## Data Model

```
budgets ──┐
          ├──► budget_categories ◄── categories
          │       (M:N, cascade)
```

| Field           | Type   | Notes                                                |
|-----------------|--------|------------------------------------------------------|
| `id`            | int    | PK                                                   |
| `name`          | text   | unique, user-chosen                                  |
| `monthly_limit` | real   | EUR per month, > 0                                   |
| `created_at`    | text   | timestamp                                            |

A budget links to its categories via `budget_categories(budget_id, category_id)`. Both sides cascade-delete: removing a budget drops the join rows; removing a category drops them too. The categories themselves are untouched.

## Functionality

### Create / update / delete
- A budget is created with a name, a monthly limit, and a set of categories.
- Names must be unique.
- Editing replaces the entire category set in one shot (atomic update).
- Deleting a budget never affects transactions or categories.

### Progress per dashboard period
For each budget, `services/budgets.py::get_budgets_progress()` computes:

| Field            | Meaning                                                                |
|------------------|------------------------------------------------------------------------|
| `scaled_limit`   | `monthly_limit × period_factor` (week ≈ 7/30.44, month 1.0, quarter 3, year 12) |
| `spent`          | Sum of expenses in the period across all linked categories             |
| `percentage`     | `spent / scaled_limit × 100`                                           |
| `bar_pct`        | `min(percentage, 100)` — clamps the progress bar width                 |
| `over_budget`    | `spent > scaled_limit`                                                 |
| `over_amount`    | `max(0, spent − scaled_limit)`                                         |

The progress bars are rendered on the dashboard alongside the KPI cards.

### Balance projection
For every full month whose last day falls inside the dashboard period **and is in the future**, the **remaining** monthly budget (`monthly_limit − actual_spent_in_that_month`) is deducted from the projected overall balance on that month's last day.

This single calculation has two important consequences:

1. The line chart's overall series steps down on each month-end by the unspent budget. The user sees a worst-case projection: "if I use up every budget, here's where my balance lands."
2. Per-account lines are unaffected. The deduction applies only to the overall total because budgets are not tied to specific accounts.

A "gap" handling kicks in when the dashboard period starts in the future: any budget projections that fall in `[today+1, date_from-1]` are summed into the **opening overall balance** so the chart begins from the correct projected starting point.

## UI Behaviour (HTMX)

| Action            | HTMX pattern                                                                  |
|-------------------|-------------------------------------------------------------------------------|
| Open create form  | `hx-get /budgets/new` → `#form-slot innerHTML`                                |
| Create budget     | `hx-post /budgets` → new card prepended; OOB clears form slot                 |
| Open edit form    | `hx-get /budgets/{id}/edit` → `#form-slot innerHTML`, pre-filled              |
| Save edit         | `hx-put /budgets/{id}` → updated card replaces existing one (OOB)             |
| Delete            | `hx-delete /budgets/{id}` → card removed                                      |

## Constraints

- `monthly_limit > 0`.
- Budget name unique.
- A budget with no categories is allowed but trivially shows 0 % progress and projects nothing.
- Limit scaling is approximate for "week" (7/30.44 ≈ 0.23). For exact week/quarter accounting, define multiple budgets if needed.

## Related Files

| Type      | Path                                            |
|-----------|-------------------------------------------------|
| Model     | `src/moneycockpit/models/budget.py`             |
| Service   | `src/moneycockpit/services/budgets.py`          |
| Router    | `src/moneycockpit/routers/budgets.py`           |
| Templates | `src/moneycockpit/templates/budgets/`           |
| Migration | `src/moneycockpit/migrations/0004_budgets.sql`  |
