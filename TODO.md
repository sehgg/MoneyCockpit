# MoneyCockpit – Todo

## Bugs & UX Fixes

- [x] **[BUG-001] Transactions:** Clicking "Edit" on a transaction that is low on the page causes the viewport to jump upward, requiring the user to scroll back down. The scroll position should remain unchanged when opening the inline edit form.
- [x] **[BUG-002] Transactions:** Newly created transactions do not appear in the list until the page is refreshed. The new row should be inserted into the table immediately after saving.

## Features

- [x] **[FEAT-001]** Backup & Restore – configurable target folder, manual backup as `.zip` (CSV dumps + raw DB), restore window with list of backups
- [x] **[FEAT-002]** Budgets – monthly limits per category with progress bars
- [x] **[FEAT-003]** Planned Transactions – future income/expenses for balance planning
- [x] **[FEAT-004]** Recurring Transactions – templates for auto-generated entries
