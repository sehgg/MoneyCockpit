-- Migration 0003: add transfer transaction type
--
-- SQLite does not support ALTER COLUMN or modifying CHECK constraints,
-- so the transactions table is recreated with:
--   - a new to_account_id column (target account for transfers)
--   - an updated CHECK constraint that allows 'transfer' as a type value

CREATE TABLE transactions_new (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    account_id    INTEGER NOT NULL REFERENCES accounts(id) ON DELETE RESTRICT,
    to_account_id INTEGER          REFERENCES accounts(id) ON DELETE RESTRICT,
    category_id   INTEGER          REFERENCES categories(id) ON DELETE SET NULL,
    type          TEXT    NOT NULL CHECK(type IN ('income', 'expense', 'transfer')),
    amount        REAL    NOT NULL CHECK(amount > 0),
    date          TEXT    NOT NULL,
    description   TEXT,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);

INSERT INTO transactions_new (id, account_id, to_account_id, category_id, type, amount, date, description, created_at)
SELECT id, account_id, NULL, category_id, type, amount, date, description, created_at
FROM transactions;

DROP TABLE transactions;
ALTER TABLE transactions_new RENAME TO transactions;
