# CLAUDE.md

## Project Overview

A **local-first personal budget tracker** ("MoneyCockpit") running entirely on macOS with a modern html-based UI.
All data stays on the user's machine (`~/.moneycockpit/MoneyCockpit.db`) – no cloud, no external services, no accounts.

**Purpose:** Track income and expenses across multiple accounts with category management,
recurring transactions, budget limits, and a time-period dashboard.

## Project Structure

```
moneycockpit/
├── CLAUDE.md                    # This file – project brief for Claude Code
├── README.md                    # Project readme
├── pyproject.toml               # Python project config, dependencies
├── .gitignore
│
├── .claude/
│   └── rules/
│       ├── coding-python.md     # Python coding conventions
│       ├── git-conventions.md   # Git and commit conventions
│       └── database.md          # Database rules
│
├── docs/
│   ├── features/                # Feature specs and acceptance criteria
│   ├── schema/                  # Database schema documentation
│   ├── roadmap/                 # Feature roadmap and phases
│   └── decisions/               # Architecture Decision Records (ADRs)
│
├── src/
│   └── moneycockpit/
│       ├── models/
│       ├── services/
│       ├── routers/
│       ├── templates/
│       ├── static/
│       └── migrations/
│
└── tests/
```

## Project TODOs

The file `TODO.md` in the root contains all open tasks for this project.

**When working on this project:**
- Check `TODO.md` at the start of each session for context
- When a TODO is completed, mark it as done
- When the user mentions a new task or problem during a session, 
  add it to `TODO.md` in the appropriate section

**When the user says something like** "note that", "we should later", 
"don't forget to", "add a TODO" — always write it to `TODO.md` immediately.

### TODO Numbering Schema

Every TODO item gets a unique ID composed of a category prefix and a 3-digit zero-padded number:

| Prefix    | Category                          | Example    |
|-----------|-----------------------------------|------------|
| `BUG-NNN` | Bugs & UX Fixes                   | `BUG-001`  |
| `FEAT-NNN`| Features & Improvements           | `FEAT-001` |
| `PIPE-NNN`| Pipeline / Roadmap items          | `PIPE-001` |

Rules:
- Numbering is **per-prefix**, starting at `001`, incrementing sequentially.
- IDs are **never reused** – completed or removed items leave a gap.
- New items always get the next available number within their prefix.
- **No sub-tasks.** Each TODO is one flat item. Detailed planning happens in plan-mode, not in TODO.md.
- **No separate Pipeline section.** All not-yet-started features belong under `## Features`.

## Feature list

### Core
1. **Accounts** – CRUD (Default: `Giro`, `Kreditkarte`, `Haushalt`)
2. **Categories** – CRUD with icon/color, seeded defaults
3. **Transactions** – CRUD Income/expense entries linked to account + category

### Visualization
4. **Dashboard** – Landing page with time-period overview (week, month, quarter, year): KPI cards, line for balance per account and overall (including trendline for overall balance), bar expenses per category, bar expenses per account

### Management
5. **Budgets** – Monthly limits per category with progress bars
6. **Planned transactions** - Future incomes and expenses to plan balances
7. **Recurring Transactions** – Templates that auto-generate entries

### Automation
8. **CSV Import/Export** – Import bank statements, export for backup

## Rules and Conventions

* Any financial data must always stay on the local machine.
* Fot testing use a temporary db in RAM not the real database (`~/.moneycockpit/MoneyCockpit.db`)

### Language rules

| Context                             | Language   |
|-------------------------------------|------------|
| All code                            | English    |
| Variable / function / class names   | English    |
| Code comments & docstrings          | English    |
| Git commit messages                 | English    |
| UI text (labels, buttons, messages) | German     |
| API error messages returned to UI   | English    |
| Documentation files                 | English    |
| File / folder names                 | English    |
| TODO.md                             | English    |
