"""CRUD operations for the transactions table."""

from __future__ import annotations

import sqlite3

from moneycockpit.models.transaction import Transaction

_SELECT = """
    SELECT
        t.id,
        t.account_id,    a.name  AS account_name,
        t.to_account_id, ta.name AS to_account_name,
        t.category_id,   c.name  AS category_name,
                         c.icon  AS category_icon,
                         c.color AS category_color,
        t.type, t.amount, t.date, t.description, t.created_at
    FROM transactions t
    JOIN      accounts   a  ON a.id  = t.account_id
    LEFT JOIN accounts   ta ON ta.id = t.to_account_id
    LEFT JOIN categories c  ON c.id  = t.category_id
"""


def _to_transaction(row: sqlite3.Row) -> Transaction:
    return Transaction(
        id=row["id"],
        account_id=row["account_id"],
        account_name=row["account_name"],
        to_account_id=row["to_account_id"],
        to_account_name=row["to_account_name"],
        category_id=row["category_id"],
        category_name=row["category_name"],
        category_icon=row["category_icon"],
        category_color=row["category_color"],
        type=row["type"],
        amount=row["amount"],
        date=row["date"],
        description=row["description"],
        created_at=row["created_at"],
    )


def list_transactions(
    conn: sqlite3.Connection,
    *,
    account_id: int | None = None,
    type_filter: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
) -> list[Transaction]:
    """Return transactions with optional filters, ordered newest first.

    Args:
        conn: An open database connection.
        account_id: Restrict to this account if given.
        type_filter: "income" or "expense" if given.
        date_from: ISO date string lower bound (inclusive).
        date_to: ISO date string upper bound (inclusive).

    Returns:
        List of Transaction dataclasses.
    """
    clauses: list[str] = []
    params: list = []

    if account_id is not None:
        clauses.append("t.account_id = ?")
        params.append(account_id)
    if type_filter in ("income", "expense", "transfer"):
        clauses.append("t.type = ?")
        params.append(type_filter)
    if date_from:
        clauses.append("t.date >= ?")
        params.append(date_from)
    if date_to:
        clauses.append("t.date <= ?")
        params.append(date_to)

    sql = _SELECT
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY t.date DESC, t.id DESC"

    return [_to_transaction(r) for r in conn.execute(sql, params).fetchall()]


def get_transaction(conn: sqlite3.Connection, transaction_id: int) -> Transaction | None:
    """Return a single transaction by primary key, or None if not found.

    Args:
        conn: An open database connection.
        transaction_id: The transaction's primary key.

    Returns:
        Transaction dataclass or None.
    """
    row = conn.execute(_SELECT + " WHERE t.id = ?", (transaction_id,)).fetchone()
    return _to_transaction(row) if row else None


def create_transaction(
    conn: sqlite3.Connection,
    *,
    account_id: int,
    type_: str,
    amount: float,
    date: str,
    to_account_id: int | None = None,
    category_id: int | None = None,
    description: str | None = None,
) -> Transaction:
    """Insert a new transaction and return it.

    Args:
        conn: An open database connection.
        account_id: Foreign key to accounts (source account for transfers).
        type_: "income", "expense", or "transfer".
        amount: Positive monetary amount.
        date: ISO 8601 date string ("YYYY-MM-DD").
        to_account_id: Target account for transfers; None otherwise.
        category_id: Optional foreign key to categories.
        description: Optional free-text note.

    Returns:
        The newly created Transaction.
    """
    cursor = conn.execute(
        """
        INSERT INTO transactions
            (account_id, to_account_id, category_id, type, amount, date, description)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            account_id,
            to_account_id or None,
            category_id or None,
            type_,
            amount,
            date,
            description or None,
        ),
    )
    tx = get_transaction(conn, cursor.lastrowid)
    assert tx is not None
    return tx


def update_transaction(
    conn: sqlite3.Connection,
    transaction_id: int,
    *,
    account_id: int,
    type_: str,
    amount: float,
    date: str,
    to_account_id: int | None = None,
    category_id: int | None = None,
    description: str | None = None,
) -> Transaction | None:
    """Update all fields of a transaction and return the updated record.

    Args:
        conn: An open database connection.
        transaction_id: The transaction's primary key.
        account_id: New account foreign key (source account for transfers).
        type_: New type ("income", "expense", or "transfer").
        amount: New positive amount.
        date: New ISO 8601 date string.
        to_account_id: New target account for transfers; None otherwise.
        category_id: New optional category foreign key.
        description: New optional description.

    Returns:
        Updated Transaction, or None if the id does not exist.
    """
    conn.execute(
        """UPDATE transactions
           SET account_id = ?, to_account_id = ?, category_id = ?, type = ?,
               amount = ?, date = ?, description = ?
           WHERE id = ?""",
        (
            account_id,
            to_account_id or None,
            category_id or None,
            type_,
            amount,
            date,
            description or None,
            transaction_id,
        ),
    )
    return get_transaction(conn, transaction_id)


def delete_transaction(conn: sqlite3.Connection, transaction_id: int) -> None:
    """Delete a transaction.

    Args:
        conn: An open database connection.
        transaction_id: The transaction's primary key.
    """
    conn.execute("DELETE FROM transactions WHERE id = ?", (transaction_id,))


def link_transaction_to_recurring(
    conn: sqlite3.Connection,
    transaction_id: int,
    recurring_id: int,
) -> None:
    """Set the recurring_id FK on an existing transaction.

    Args:
        conn: An open database connection.
        transaction_id: The transaction's primary key.
        recurring_id: The recurring transaction's primary key to link.
    """
    conn.execute(
        "UPDATE transactions SET recurring_id = ? WHERE id = ?",
        (recurring_id, transaction_id),
    )


def bulk_delete_transactions(conn: sqlite3.Connection, ids: list[int]) -> None:
    """Delete multiple transactions by primary key.

    Args:
        conn: An open database connection.
        ids: List of transaction primary keys to delete. Empty list is a no-op.
    """
    if not ids:
        return
    placeholders = ",".join("?" * len(ids))
    conn.execute(f"DELETE FROM transactions WHERE id IN ({placeholders})", ids)
