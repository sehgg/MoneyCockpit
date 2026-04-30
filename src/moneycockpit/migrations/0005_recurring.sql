-- recurring_transactions: templates for auto-generated entries
CREATE TABLE IF NOT EXISTS recurring_transactions (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT    NOT NULL,
    type            TEXT    NOT NULL CHECK (type IN ('income', 'expense', 'transfer')),
    amount          REAL    NOT NULL CHECK (amount > 0),
    account_id      INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    to_account_id   INTEGER REFERENCES accounts(id) ON DELETE SET NULL,
    category_id     INTEGER REFERENCES categories(id) ON DELETE SET NULL,
    recurrence      TEXT    NOT NULL CHECK (recurrence IN ('monthly', 'quarterly', 'yearly')),
    next_date       TEXT    NOT NULL,
    start_date      TEXT    NOT NULL,
    end_date        TEXT,
    created_at      TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- recurring_transaction_rules: description text -> recurring_id for CSV auto-match
CREATE TABLE IF NOT EXISTS recurring_transaction_rules (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    recurring_id    INTEGER NOT NULL REFERENCES recurring_transactions(id) ON DELETE CASCADE,
    description     TEXT    NOT NULL UNIQUE,
    created_at      TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- Link actual transactions back to their recurring template
ALTER TABLE transactions ADD COLUMN recurring_id INTEGER REFERENCES recurring_transactions(id) ON DELETE SET NULL;
