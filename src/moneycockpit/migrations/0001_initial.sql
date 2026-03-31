-- Migration 0001: initial schema

CREATE TABLE icons (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name  TEXT NOT NULL UNIQUE,   -- Lucide icon name, e.g. "shopping-cart"
    label TEXT NOT NULL           -- German display label, e.g. "Einkaufen"
);

CREATE TABLE accounts (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE categories (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL UNIQUE,
    icon       TEXT NOT NULL,     -- references icons.name (soft reference)
    color      TEXT NOT NULL,     -- hex color, e.g. "#4CAF50"
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE transactions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    account_id  INTEGER NOT NULL REFERENCES accounts(id) ON DELETE RESTRICT,
    category_id INTEGER          REFERENCES categories(id) ON DELETE SET NULL,
    type        TEXT    NOT NULL CHECK(type IN ('income', 'expense')),
    amount      REAL    NOT NULL CHECK(amount > 0),
    date        TEXT    NOT NULL,   -- ISO 8601: "YYYY-MM-DD"
    description TEXT,
    created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
)
