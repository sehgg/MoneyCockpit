# MoneyCockpit – Todo

## Bugs & UX Fixes

- [ ] **[BUG-001] Transactions:** Clicking "Edit" on a transaction that is low on the page causes the viewport to jump upward, requiring the user to scroll back down. The scroll position should remain unchanged when opening the inline edit form.
- [ ] **[BUG-002] Transactions:** Newly created transactions do not appear in the list until the page is refreshed. The new row should be inserted into the table immediately after saving.

## Features

### Backup & Restore
- [ ] **[FEAT-001]** Configurable backup target folder in settings
- [ ] **[FEAT-002]** Manual backup button (no autostart)
- [ ] **[FEAT-003]** Backup format: `.zip` containing CSV dumps of all tables + raw DB file
- [ ] **[FEAT-004]** Restore window: list of all available backups sorted by date
- [ ] **[FEAT-005]** Full restore: replace entire DB with selected backup (no pre-backup)

## Pipeline (CLAUDE.md Roadmap)

- [ ] **[PIPE-001]** Budgets – monthly limits per category with progress bars
- [ ] **[PIPE-002]** Planned Transactions – future income/expenses for balance planning
- [ ] **[PIPE-003]** Recurring Transactions – templates for auto-generated entries
- [ ] **[PIPE-004]** CSV Export – export as backup (standalone feature, separate from Backup & Restore)
