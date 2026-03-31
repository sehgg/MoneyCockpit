# ADR-006: Category Deletion — ON DELETE SET NULL

**Status:** Accepted  
**Date:** 2026-03-31

## Context

When a user deletes a category, there are two possible behaviours for transactions that reference it:

1. **Block deletion** (`ON DELETE RESTRICT`) — refuse to delete the category while any transaction still references it, forcing the user to re-categorise transactions first.
2. **Nullify the reference** (`ON DELETE SET NULL`) — allow deletion and set `category_id = NULL` on all linked transactions.
3. **Cascade deletion** (`ON DELETE CASCADE`) — delete all linked transactions along with the category.

## Decision

Use **`ON DELETE SET NULL`** for the `transactions.category_id` foreign key.

Transactions retain all their other data (amount, date, account, description). Their category becomes `NULL`, displayed as "–" in the UI. The transactions still appear in charts and totals; uncategorised expenses are grouped into an "Unkategorisiert" bucket in the dashboard charts.

## Rationale

**`ON DELETE RESTRICT`** was rejected because it creates a poor user experience: to delete an unused category the user would have to manually edit every transaction that references it, which is tedious and error-prone.

**`ON DELETE CASCADE`** was rejected outright because silently deleting financial transactions when removing a category is destructive and almost certainly not the user's intent. Financial data should never be deleted as a side effect of an unrelated UI action.

**`ON DELETE SET NULL`** preserves the financial record (the transaction still exists with its correct amount and date) while cleanly removing the category association. The user can later re-categorise those transactions if needed.

## Consequences

- Deleting a category never triggers data loss.
- The dashboard will correctly include formerly-categorised expenses in the "Unkategorisiert" bar after a category is deleted.
- A future "re-categorise uncategorised transactions" workflow could filter on `category_id IS NULL` as a starting point.
