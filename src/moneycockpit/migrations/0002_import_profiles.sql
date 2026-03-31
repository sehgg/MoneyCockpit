-- Migration 0002: import_profiles table

CREATE TABLE import_profiles (
    id                       INTEGER PRIMARY KEY AUTOINCREMENT,
    name                     TEXT NOT NULL UNIQUE,
    date_column              TEXT NOT NULL,
    date_format              TEXT NOT NULL,
    amount_column            TEXT NOT NULL,
    amount_decimal_separator TEXT NOT NULL DEFAULT ',',
    type_column              TEXT,
    type_income_value        TEXT,
    description_column       TEXT,
    category_column          TEXT,
    csv_delimiter            TEXT NOT NULL,
    csv_encoding             TEXT NOT NULL DEFAULT 'utf-8',
    created_at               TEXT NOT NULL DEFAULT (datetime('now'))
)
