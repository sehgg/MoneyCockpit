# Documentation Index

Start here when the codebase is new to you.

## High-level reading order

1. [`ARCHITECTURE.md`](ARCHITECTURE.md) — module map, layering rules, request lifecycle, conventions.
2. [`schema/schema.md`](schema/schema.md) — every table, every foreign-key policy, the migration order.
3. [`decisions/`](decisions/) — Architecture Decision Records (ADRs) explaining the *why* of each load-bearing choice.
4. [`features/`](features/) — per-feature behaviour specs (data model, CRUD, UI, edge cases).

## ADRs

| #   | Title                                                              |
|-----|--------------------------------------------------------------------|
| 001 | [Tech Stack](decisions/001-tech-stack.md)                          |
| 002 | [Database — SQLite + Custom Migration Runner](decisions/002-database.md) |
| 003 | [Frontend — HTMX with Server-Side Rendering](decisions/003-frontend-htmx.md) |
| 004 | [Icon System — User-Editable Lucide Set](decisions/004-icon-system.md) |
| 005 | [Dashboard Trendline — Linear Regression](decisions/005-dashboard-trendline.md) |
| 006 | [Category Deletion — `ON DELETE SET NULL`](decisions/006-category-deletion.md) |

## Features

| Domain                  | Doc                                                              |
|-------------------------|------------------------------------------------------------------|
| Accounts                | [`features/accounts.md`](features/accounts.md)                   |
| Categories              | [`features/categories.md`](features/categories.md)               |
| Transactions            | [`features/transactions.md`](features/transactions.md)           |
| Dashboard               | [`features/dashboard.md`](features/dashboard.md)                 |
| Budgets                 | [`features/budgets.md`](features/budgets.md)                     |
| Recurring transactions  | [`features/recurring-transactions.md`](features/recurring-transactions.md) |
| CSV import              | [`features/csv-import.md`](features/csv-import.md)               |
| CSV split editor        | [`features/csv-import-split.md`](features/csv-import-split.md)   |
| Backup & restore        | [`features/backup.md`](features/backup.md)                       |

## Quick links

- Dev setup, testing, linting → [root README](../README.md)
- How to contribute → [`CONTRIBUTING.md`](../CONTRIBUTING.md)
- Release history → [`CHANGELOG.md`](../CHANGELOG.md)
