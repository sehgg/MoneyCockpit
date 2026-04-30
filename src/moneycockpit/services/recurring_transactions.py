"""CRUD, projection, and rule services for recurring transactions."""

from __future__ import annotations

import calendar
import sqlite3
from datetime import date, timedelta

from moneycockpit.models.recurring_transaction import RecurringTransaction

# ---------------------------------------------------------------------------
# Date helpers
# ---------------------------------------------------------------------------


def _advance_date(d: date, recurrence: str) -> date:
    """Advance a date by one recurrence interval.

    Args:
        d: The date to advance.
        recurrence: One of "monthly", "quarterly", "yearly".

    Returns:
        The next occurrence date, clamped to the last day of the month when
        the original day does not exist in the target month.
    """
    if recurrence == "monthly":
        month = d.month % 12 + 1 if d.month == 12 else d.month + 1
        year = d.year + 1 if d.month == 12 else d.year
        last_day = calendar.monthrange(year, month)[1]
        return date(year, month, min(d.day, last_day))

    if recurrence == "quarterly":
        month = d.month + 3
        year = d.year
        if month > 12:
            month -= 12
            year += 1
        last_day = calendar.monthrange(year, month)[1]
        return date(year, month, min(d.day, last_day))

    # yearly
    try:
        return date(d.year + 1, d.month, d.day)
    except ValueError:
        return date(d.year + 1, d.month, 28)


def _occurrence_window(date_str: str, recurrence: str) -> str:
    """Return a canonical key for the occurrence window that contains a date.

    Args:
        date_str: ISO date string.
        recurrence: One of "monthly", "quarterly", "yearly".

    Returns:
        A string key used to determine whether two dates fall in the same
        occurrence window (e.g. "2026-04" for monthly, "2026-Q2" for quarterly).
    """
    d = date.fromisoformat(date_str)
    if recurrence == "monthly":
        return f"{d.year}-{d.month:02d}"
    if recurrence == "quarterly":
        q = (d.month - 1) // 3 + 1
        return f"{d.year}-Q{q}"
    return str(d.year)


def _compute_next_occurrence(
    next_date_str: str,
    recurrence: str,
    end_date_str: str | None,
) -> str | None:
    """Find the first occurrence date after today.

    Args:
        next_date_str: ISO base date stored on the recurring transaction.
        recurrence: One of "monthly", "quarterly", "yearly".
        end_date_str: Optional ISO end date.

    Returns:
        ISO date string of the next future occurrence, or None if expired.
    """
    today = date.today()
    end = date.fromisoformat(end_date_str) if end_date_str else None
    current = date.fromisoformat(next_date_str)

    while current <= today:
        current = _advance_date(current, recurrence)
        if end and current > end:
            return None

    if end and current > end:
        return None
    return str(current)


# ---------------------------------------------------------------------------
# DB helpers
# ---------------------------------------------------------------------------


def _to_recurring(row: sqlite3.Row) -> RecurringTransaction:
    next_occ = _compute_next_occurrence(row["next_date"], row["recurrence"], row["end_date"])
    return RecurringTransaction(
        id=row["id"],
        name=row["name"],
        type=row["type"],
        amount=row["amount"],
        account_id=row["account_id"],
        account_name=row["account_name"] or "",
        to_account_id=row["to_account_id"],
        to_account_name=row["to_account_name"],
        category_id=row["category_id"],
        category_name=row["category_name"],
        recurrence=row["recurrence"],
        next_date=row["next_date"],
        start_date=row["start_date"],
        end_date=row["end_date"],
        created_at=row["created_at"],
        next_occurrence=next_occ,
    )


_SELECT = """
    SELECT
        rt.id, rt.name, rt.type, rt.amount,
        rt.account_id, a.name AS account_name,
        rt.to_account_id, ta.name AS to_account_name,
        rt.category_id, c.name AS category_name,
        rt.recurrence, rt.next_date, rt.start_date, rt.end_date, rt.created_at
    FROM recurring_transactions rt
    JOIN accounts a ON a.id = rt.account_id
    LEFT JOIN accounts ta ON ta.id = rt.to_account_id
    LEFT JOIN categories c ON c.id = rt.category_id
"""


# ---------------------------------------------------------------------------
# CRUD
# ---------------------------------------------------------------------------


def list_recurring_transactions(conn: sqlite3.Connection) -> list[RecurringTransaction]:
    """Return all recurring transactions ordered by name.

    Args:
        conn: An open database connection.

    Returns:
        List of RecurringTransaction dataclasses.
    """
    rows = conn.execute(_SELECT + " ORDER BY rt.name COLLATE NOCASE").fetchall()
    return [_to_recurring(r) for r in rows]


def get_recurring_transaction(conn: sqlite3.Connection, rt_id: int) -> RecurringTransaction | None:
    """Return a single recurring transaction by primary key, or None.

    Args:
        conn: An open database connection.
        rt_id: The recurring transaction's primary key.

    Returns:
        RecurringTransaction dataclass or None.
    """
    row = conn.execute(_SELECT + " WHERE rt.id = ?", (rt_id,)).fetchone()
    return _to_recurring(row) if row else None


def create_recurring_transaction(
    conn: sqlite3.Connection,
    *,
    name: str,
    type_: str,
    amount: float,
    account_id: int,
    to_account_id: int | None,
    category_id: int | None,
    recurrence: str,
    next_date: str,
    start_date: str,
    end_date: str | None,
) -> RecurringTransaction:
    """Insert a new recurring transaction and return it.

    Args:
        conn: An open database connection.
        name: Display name.
        type_: One of "income", "expense", "transfer".
        amount: Expected amount (positive).
        account_id: Source account foreign key.
        to_account_id: Target account foreign key (transfers only).
        category_id: Optional category foreign key.
        recurrence: One of "monthly", "quarterly", "yearly".
        next_date: ISO date – base date for occurrence calculation.
        start_date: ISO date – first valid occurrence date.
        end_date: Optional ISO date – no occurrences after this date.

    Returns:
        The newly created RecurringTransaction.
    """
    cursor = conn.execute(
        """INSERT INTO recurring_transactions
           (name, type, amount, account_id, to_account_id, category_id,
            recurrence, next_date, start_date, end_date)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            name.strip(),
            type_,
            amount,
            account_id,
            to_account_id,
            category_id,
            recurrence,
            next_date,
            start_date,
            end_date or None,
        ),
    )
    rt = get_recurring_transaction(conn, cursor.lastrowid)
    assert rt is not None
    return rt


def update_recurring_transaction(
    conn: sqlite3.Connection,
    rt_id: int,
    *,
    name: str,
    type_: str,
    amount: float,
    account_id: int,
    to_account_id: int | None,
    category_id: int | None,
    recurrence: str,
    next_date: str,
    start_date: str,
    end_date: str | None,
) -> RecurringTransaction | None:
    """Update a recurring transaction and return the updated record.

    Args:
        conn: An open database connection.
        rt_id: The recurring transaction's primary key.
        name: New display name.
        type_: New type.
        amount: New expected amount.
        account_id: New source account.
        to_account_id: New target account (transfers only).
        category_id: New category.
        recurrence: New recurrence interval.
        next_date: New base date.
        start_date: New start date.
        end_date: New end date (or None).

    Returns:
        Updated RecurringTransaction or None if not found.
    """
    conn.execute(
        """UPDATE recurring_transactions SET
           name=?, type=?, amount=?, account_id=?, to_account_id=?, category_id=?,
           recurrence=?, next_date=?, start_date=?, end_date=?
           WHERE id=?""",
        (
            name.strip(),
            type_,
            amount,
            account_id,
            to_account_id,
            category_id,
            recurrence,
            next_date,
            start_date,
            end_date or None,
            rt_id,
        ),
    )
    return get_recurring_transaction(conn, rt_id)


def delete_recurring_transaction(conn: sqlite3.Connection, rt_id: int) -> None:
    """Delete a recurring transaction (cascade removes its rules).

    Args:
        conn: An open database connection.
        rt_id: The recurring transaction's primary key.
    """
    conn.execute("DELETE FROM recurring_transactions WHERE id = ?", (rt_id,))


# ---------------------------------------------------------------------------
# Description rules for CSV auto-matching
# ---------------------------------------------------------------------------


def get_description_rules(conn: sqlite3.Connection) -> dict[str, int]:
    """Return all description → recurring_id rules.

    Args:
        conn: An open database connection.

    Returns:
        Dict mapping description strings to recurring transaction IDs.
    """
    rows = conn.execute(
        "SELECT description, recurring_id FROM recurring_transaction_rules"
    ).fetchall()
    return {r["description"]: r["recurring_id"] for r in rows}


def upsert_description_rule(conn: sqlite3.Connection, recurring_id: int, description: str) -> None:
    """Create or update a description → recurring_id rule.

    Args:
        conn: An open database connection.
        recurring_id: The recurring transaction's primary key.
        description: The description string to match.
    """
    conn.execute(
        """INSERT INTO recurring_transaction_rules (recurring_id, description)
           VALUES (?, ?)
           ON CONFLICT(description) DO UPDATE SET recurring_id = excluded.recurring_id""",
        (recurring_id, description.strip()),
    )


# ---------------------------------------------------------------------------
# Projection for dashboard balance chart
# ---------------------------------------------------------------------------


def get_projected_deltas(
    conn: sqlite3.Connection,
    date_from: date,
    date_to: date,
) -> dict[str, dict[int, float]]:
    """Compute projected balance deltas from active recurring transactions.

    Only future occurrences (after today) that have not been consumed by an
    actual transaction with ``recurring_id`` set are included.

    Args:
        conn: An open database connection.
        date_from: Period start (inclusive).
        date_to: Period end (inclusive).

    Returns:
        Dict mapping ISO date strings to per-account-id net deltas.
    """
    today = date.today()

    rows = conn.execute(
        """
        SELECT rt.id, rt.type, rt.amount, rt.account_id, rt.to_account_id,
               rt.recurrence, rt.next_date, rt.start_date, rt.end_date
        FROM recurring_transactions rt
        WHERE rt.start_date <= ?
          AND (rt.end_date IS NULL OR rt.end_date >= ?)
        """,
        (str(date_to), str(date_from)),
    ).fetchall()

    if not rows:
        return {}

    interval_map = {r["id"]: r["recurrence"] for r in rows}

    # Build consumed windows per recurring transaction
    consumed: dict[int, set[str]] = {}
    consumed_rows = conn.execute(
        "SELECT recurring_id, date FROM transactions WHERE recurring_id IS NOT NULL"
    ).fetchall()
    for crow in consumed_rows:
        rid = crow["recurring_id"]
        if rid not in interval_map:
            continue
        window = _occurrence_window(crow["date"], interval_map[rid])
        consumed.setdefault(rid, set()).add(window)

    result: dict[str, dict[int, float]] = {}

    for r in rows:
        rt_id = r["id"]
        recurrence = r["recurrence"]
        end = date.fromisoformat(r["end_date"]) if r["end_date"] else None
        start = date.fromisoformat(r["start_date"])

        # Lower bound: strictly in the future AND within [date_from, start]
        lower = max(date_from, start, today + timedelta(days=1))

        # Fast-forward from next_date to the first occurrence >= lower
        current = date.fromisoformat(r["next_date"])
        while current < lower:
            current = _advance_date(current, recurrence)

        while current <= date_to:
            if end and current > end:
                break
            window = _occurrence_window(str(current), recurrence)
            if window not in consumed.get(rt_id, set()):
                date_str = str(current)
                result.setdefault(date_str, {})
                aid = r["account_id"]
                if r["type"] == "income":
                    result[date_str][aid] = result[date_str].get(aid, 0.0) + r["amount"]
                elif r["type"] == "expense":
                    result[date_str][aid] = result[date_str].get(aid, 0.0) - r["amount"]
                else:  # transfer
                    result[date_str][aid] = result[date_str].get(aid, 0.0) - r["amount"]
                    to_aid = r["to_account_id"]
                    if to_aid is not None:
                        result[date_str][to_aid] = result[date_str].get(to_aid, 0.0) + r["amount"]
            current = _advance_date(current, recurrence)

    return result
