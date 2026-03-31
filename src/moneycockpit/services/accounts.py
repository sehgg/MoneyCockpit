"""CRUD operations for the accounts table."""

from __future__ import annotations

import sqlite3

from moneycockpit.models.account import Account

_SELECT = """
    SELECT a.id, a.name, a.created_at,
           COUNT(t.id) AS transaction_count
    FROM accounts a
    LEFT JOIN transactions t ON t.account_id = a.id
"""
_GROUP = " GROUP BY a.id"


def _to_account(row: sqlite3.Row) -> Account:
    return Account(
        id=row["id"],
        name=row["name"],
        created_at=row["created_at"],
        transaction_count=row["transaction_count"],
    )


def list_accounts(conn: sqlite3.Connection) -> list[Account]:
    """Return all accounts ordered by name, each with its transaction count.

    Args:
        conn: An open database connection.

    Returns:
        List of Account dataclasses.
    """
    rows = conn.execute(
        _SELECT + _GROUP + " ORDER BY a.name COLLATE NOCASE"
    ).fetchall()
    return [_to_account(r) for r in rows]


def get_account(conn: sqlite3.Connection, account_id: int) -> Account | None:
    """Return a single account by primary key, or None if not found.

    Args:
        conn: An open database connection.
        account_id: The account's primary key.

    Returns:
        Account dataclass or None.
    """
    row = conn.execute(
        _SELECT + " WHERE a.id = ?" + _GROUP, (account_id,)
    ).fetchone()
    return _to_account(row) if row else None


def create_account(conn: sqlite3.Connection, name: str) -> Account:
    """Insert a new account and return it.

    Args:
        conn: An open database connection.
        name: Display name for the account (must be unique).

    Returns:
        The newly created Account.

    Raises:
        sqlite3.IntegrityError: If an account with the same name already exists.
    """
    cursor = conn.execute("INSERT INTO accounts (name) VALUES (?)", (name.strip(),))
    account = get_account(conn, cursor.lastrowid)
    assert account is not None
    return account


def update_account(conn: sqlite3.Connection, account_id: int, name: str) -> Account | None:
    """Update an account's name and return the updated record.

    Args:
        conn: An open database connection.
        account_id: The account's primary key.
        name: New display name (must be unique).

    Returns:
        Updated Account, or None if the id does not exist.

    Raises:
        sqlite3.IntegrityError: If the new name conflicts with an existing account.
    """
    conn.execute(
        "UPDATE accounts SET name = ? WHERE id = ?", (name.strip(), account_id)
    )
    return get_account(conn, account_id)


def delete_account(conn: sqlite3.Connection, account_id: int) -> None:
    """Delete an account.

    Args:
        conn: An open database connection.
        account_id: The account's primary key.

    Raises:
        sqlite3.IntegrityError: If transactions referencing this account still exist.
    """
    conn.execute("DELETE FROM accounts WHERE id = ?", (account_id,))
