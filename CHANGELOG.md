# Changelog

All notable changes to MoneyCockpit are documented here. The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] – 2026-05-02

First public release. Feature-complete for the original scope.

### Added

- **Accounts** — CRUD with seeded defaults (`Giro`, `Kreditkarte`, `Haushalt`). Deletion blocked while transactions reference the account.
- **Categories** — CRUD with Lucide icons and hex colours. User-editable icon set stored in the database. Category deletion sets `transactions.category_id = NULL` (no data loss).
- **Transactions** — Full CRUD for income, expense, and transfer rows. Filterable by account, type, and date range. Inline edit, scroll-position-preserving HTMX swaps. "Convert to recurring" promotes any transaction into a recurring template.
- **Dashboard** — KPI cards (Einnahmen / Ausgaben / Netto / Kontostand), balance line chart with per-account series and a linear-regression trendline, expense bar charts by category and account. Period filter for week / month / quarter / year with prev/next navigation.
- **Budgets** — Named monthly limits over multiple categories, scaled to the dashboard period. Remaining budget on each future month-end is deducted from the projected overall balance line.
- **Recurring transactions** — Templates with monthly / quarterly / yearly recurrence, optional end date. Future occurrences are projected onto the dashboard balance line and skipped once realised. Description-based auto-match on CSV import.
- **CSV import** — Multi-step wizard: upload, column mapping, preview with per-row editing, confirm. Saved import profiles for reusable bank-specific mappings. Duplicate detection on `(account, date, amount)`. Inline split editor for distributing a single CSV row across multiple transactions.
- **Backup & restore** — Manual ZIP backups (raw SQLite snapshot via the Online Backup API + per-table CSV exports) into a user-configured folder. Restore replaces the live DB atomically. Native macOS folder picker via `osascript`.

### Notes

- Local-first: data lives at `~/.moneycockpit/MoneyCockpit.db`. No cloud, no telemetry, no accounts.
- macOS only (the folder picker uses `osascript`; everything else is portable).
- Single-user — no auth.

[1.0.0]: https://github.com/your-org/moneycockpit/releases/tag/v1.0.0
