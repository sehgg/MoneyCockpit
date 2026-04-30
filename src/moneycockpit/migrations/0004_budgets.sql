-- budgets: named groups of categories with a monthly spending limit
CREATE TABLE IF NOT EXISTS budgets (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT    NOT NULL UNIQUE,
    monthly_limit REAL    NOT NULL CHECK (monthly_limit > 0),
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- budget_categories: many-to-many mapping with cascade deletes on both sides
CREATE TABLE IF NOT EXISTS budget_categories (
    budget_id   INTEGER NOT NULL REFERENCES budgets(id)    ON DELETE CASCADE,
    category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE CASCADE,
    PRIMARY KEY (budget_id, category_id)
);
