"""Seed default data on first run."""

from __future__ import annotations

import sqlite3

from moneycockpit.config import DB_PATH

_DEFAULT_ICONS: list[tuple[str, str]] = [
    ("shopping-cart", "Einkaufen"),
    ("home", "Wohnen"),
    ("car", "Auto"),
    ("utensils", "Restaurant"),
    ("heart-pulse", "Gesundheit"),
    ("graduation-cap", "Bildung"),
    ("plane", "Reisen"),
    ("shirt", "Kleidung"),
    ("wifi", "Internet"),
    ("gamepad-2", "Freizeit"),
    ("gift", "Geschenke"),
    ("briefcase", "Arbeit"),
    ("coffee", "Café"),
    ("music", "Unterhaltung"),
    ("book", "Bücher"),
    ("dumbbell", "Sport"),
    ("baby", "Familie"),
    ("paw-print", "Haustiere"),
    ("wrench", "Reparaturen"),
    ("tv", "Streaming"),
    ("fuel", "Tanken"),
    ("train", "ÖPNV"),
    ("shield", "Versicherung"),
    ("piggy-bank", "Sparen"),
    ("circle-dollar-sign", "Einkommen"),
    ("trending-up", "Investments"),
    ("stethoscope", "Arzt"),
    ("scissors", "Friseur"),
    ("package", "Lieferungen"),
    ("zap", "Energie"),
]

_DEFAULT_ACCOUNTS: list[str] = ["Giro", "Kreditkarte", "Haushalt"]

# (name, icon, color)
_DEFAULT_CATEGORIES: list[tuple[str, str, str]] = [
    ("Lebensmittel", "shopping-cart", "#4CAF50"),
    ("Wohnen", "home", "#2196F3"),
    ("Transport", "car", "#FF9800"),
    ("Restaurant", "utensils", "#E91E63"),
    ("Gesundheit", "heart-pulse", "#F44336"),
    ("Bildung", "graduation-cap", "#00BCD4"),
    ("Freizeit", "gamepad-2", "#9C27B0"),
    ("Gehalt", "circle-dollar-sign", "#43A047"),
    ("Sonstiges", "package", "#9E9E9E"),
]


def seed_defaults() -> None:
    """Insert default icons, accounts, and categories if the tables are empty.

    This function is idempotent: running it on an already-seeded database
    has no effect.
    """
    conn = sqlite3.connect(str(DB_PATH))
    try:
        _seed_icons(conn)
        _seed_accounts(conn)
        _seed_categories(conn)
        conn.commit()
    finally:
        conn.close()


def _seed_icons(conn: sqlite3.Connection) -> None:
    """Seed the icons table if it is empty.

    Args:
        conn: An open SQLite connection.
    """
    if conn.execute("SELECT COUNT(*) FROM icons").fetchone()[0] > 0:
        return
    conn.executemany(
        "INSERT INTO icons (name, label) VALUES (?, ?)",
        _DEFAULT_ICONS,
    )


def _seed_accounts(conn: sqlite3.Connection) -> None:
    """Seed the accounts table if it is empty.

    Args:
        conn: An open SQLite connection.
    """
    if conn.execute("SELECT COUNT(*) FROM accounts").fetchone()[0] > 0:
        return
    conn.executemany(
        "INSERT INTO accounts (name) VALUES (?)",
        [(name,) for name in _DEFAULT_ACCOUNTS],
    )


def _seed_categories(conn: sqlite3.Connection) -> None:
    """Seed the categories table if it is empty.

    Args:
        conn: An open SQLite connection.
    """
    if conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0] > 0:
        return
    conn.executemany(
        "INSERT INTO categories (name, icon, color) VALUES (?, ?, ?)",
        _DEFAULT_CATEGORIES,
    )
