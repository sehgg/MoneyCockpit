"""CRUD operations for the budgets and budget_categories tables."""

from __future__ import annotations

import calendar
import sqlite3
from datetime import date

from moneycockpit.models.budget import Budget, BudgetProgress

_PERIOD_SCALE: dict[str, float] = {
    "week": 7 / 30.44,
    "month": 1.0,
    "quarter": 3.0,
    "year": 12.0,
}


def _to_budget(row: sqlite3.Row, conn: sqlite3.Connection) -> Budget:
    cat_rows = conn.execute(
        """
        SELECT c.id, c.name
        FROM budget_categories bc
        JOIN categories c ON c.id = bc.category_id
        WHERE bc.budget_id = ?
        ORDER BY c.name COLLATE NOCASE
        """,
        (row["id"],),
    ).fetchall()
    return Budget(
        id=row["id"],
        name=row["name"],
        monthly_limit=row["monthly_limit"],
        created_at=row["created_at"],
        category_ids=[r["id"] for r in cat_rows],
        category_names=[r["name"] for r in cat_rows],
    )


def list_budgets(conn: sqlite3.Connection) -> list[Budget]:
    """Return all budgets ordered by name, each with their assigned categories.

    Args:
        conn: An open database connection.

    Returns:
        List of Budget dataclasses.
    """
    rows = conn.execute(
        "SELECT id, name, monthly_limit, created_at FROM budgets ORDER BY name COLLATE NOCASE"
    ).fetchall()
    return [_to_budget(r, conn) for r in rows]


def get_budget(conn: sqlite3.Connection, budget_id: int) -> Budget | None:
    """Return a single budget by primary key with its categories, or None if not found.

    Args:
        conn: An open database connection.
        budget_id: The budget's primary key.

    Returns:
        Budget dataclass or None.
    """
    row = conn.execute(
        "SELECT id, name, monthly_limit, created_at FROM budgets WHERE id = ?",
        (budget_id,),
    ).fetchone()
    return _to_budget(row, conn) if row else None


def create_budget(
    conn: sqlite3.Connection,
    name: str,
    monthly_limit: float,
    category_ids: list[int],
) -> Budget:
    """Insert a new budget and assign categories to it.

    Args:
        conn: An open database connection.
        name: Display name (must be unique).
        monthly_limit: Monthly spending limit in EUR.
        category_ids: IDs of categories to assign.

    Returns:
        The newly created Budget.

    Raises:
        sqlite3.IntegrityError: If a budget with the same name already exists.
    """
    cursor = conn.execute(
        "INSERT INTO budgets (name, monthly_limit) VALUES (?, ?)",
        (name.strip(), monthly_limit),
    )
    budget_id = cursor.lastrowid
    _set_categories(conn, budget_id, category_ids)
    budget = get_budget(conn, budget_id)
    assert budget is not None
    return budget


def update_budget(
    conn: sqlite3.Connection,
    budget_id: int,
    name: str,
    monthly_limit: float,
    category_ids: list[int],
) -> Budget | None:
    """Update a budget's name, limit, and category assignments.

    Args:
        conn: An open database connection.
        budget_id: The budget's primary key.
        name: New display name.
        monthly_limit: New monthly spending limit.
        category_ids: New set of category IDs (replaces existing assignments).

    Returns:
        Updated Budget, or None if the id does not exist.

    Raises:
        sqlite3.IntegrityError: If the new name conflicts with an existing budget.
    """
    conn.execute(
        "UPDATE budgets SET name = ?, monthly_limit = ? WHERE id = ?",
        (name.strip(), monthly_limit, budget_id),
    )
    _set_categories(conn, budget_id, category_ids)
    return get_budget(conn, budget_id)


def delete_budget(conn: sqlite3.Connection, budget_id: int) -> None:
    """Delete a budget (cascade removes its category assignments).

    Args:
        conn: An open database connection.
        budget_id: The budget's primary key.
    """
    conn.execute("DELETE FROM budgets WHERE id = ?", (budget_id,))


def _set_categories(conn: sqlite3.Connection, budget_id: int, category_ids: list[int]) -> None:
    conn.execute("DELETE FROM budget_categories WHERE budget_id = ?", (budget_id,))
    for cid in category_ids:
        conn.execute(
            "INSERT OR IGNORE INTO budget_categories (budget_id, category_id) VALUES (?, ?)",
            (budget_id, cid),
        )


def get_budgets_progress(
    conn: sqlite3.Connection,
    date_from: date,
    date_to: date,
    period: str,
) -> list[BudgetProgress]:
    """Compute spending progress for all budgets within the given date range.

    Args:
        conn: An open database connection.
        date_from: Period start (inclusive).
        date_to: Period end (inclusive).
        period: One of "week", "month", "quarter", "year" – used to scale the monthly limit.

    Returns:
        List of BudgetProgress, one per budget ordered by name.
    """
    scale = _PERIOD_SCALE.get(period, 1.0)
    budgets = list_budgets(conn)
    result = []

    for budget in budgets:
        if budget.category_ids:
            placeholders = ",".join("?" * len(budget.category_ids))
            row = conn.execute(
                f"""
                SELECT COALESCE(SUM(amount), 0) AS total
                FROM transactions
                WHERE type = 'expense'
                  AND category_id IN ({placeholders})
                  AND date >= ? AND date <= ?
                """,
                (*budget.category_ids, str(date_from), str(date_to)),
            ).fetchone()
            spent = float(row["total"])
        else:
            spent = 0.0

        scaled_limit = round(budget.monthly_limit * scale, 2)
        percentage = round(spent / scaled_limit * 100, 1) if scaled_limit > 0 else 0.0
        over_budget = spent > scaled_limit

        result.append(
            BudgetProgress(
                id=budget.id,
                name=budget.name,
                scaled_limit=scaled_limit,
                spent=round(spent, 2),
                percentage=percentage,
                bar_pct=round(min(percentage, 100.0), 1),
                over_budget=over_budget,
                over_amount=round(max(0.0, spent - scaled_limit), 2),
                category_names=budget.category_names,
            )
        )

    return result


def get_budget_projections(
    conn: sqlite3.Connection,
    date_from: date,
    date_to: date,
) -> dict[str, float]:
    """Return projected budget deductions keyed by ISO last-day-of-month strings.

    For each month whose last day falls within [date_from, date_to] AND is >= today,
    computes remaining budget = monthly_limit - actual spending in that month.
    Only real (non-projected) transactions count against the budget.

    Args:
        conn: An open database connection.
        date_from: Period start (inclusive).
        date_to: Period end (inclusive).

    Returns:
        Dict mapping ISO date strings (last days of months) to total remaining
        budget amounts that will be deducted from the overall balance.
    """
    today = date.today()
    budgets = list_budgets(conn)
    if not budgets:
        return {}

    result: dict[str, float] = {}
    current_month_start = date_from.replace(day=1)

    while current_month_start <= date_to:
        year, month = current_month_start.year, current_month_start.month
        last_day_num = calendar.monthrange(year, month)[1]
        last_day = date(year, month, last_day_num)

        if last_day >= today and last_day <= date_to:
            month_start_str = str(current_month_start)
            month_end_str = str(last_day)
            total_deduction = 0.0

            for budget in budgets:
                if not budget.category_ids:
                    continue
                placeholders = ",".join("?" * len(budget.category_ids))
                row = conn.execute(
                    f"""SELECT COALESCE(SUM(amount), 0.0) AS spent
                        FROM transactions
                        WHERE category_id IN ({placeholders})
                          AND type = 'expense'
                          AND date >= ? AND date <= ?""",
                    (*budget.category_ids, month_start_str, month_end_str),
                ).fetchone()
                spent = float(row["spent"]) if row else 0.0
                remaining = max(0.0, budget.monthly_limit - spent)
                total_deduction += remaining

            if total_deduction > 0.0:
                result[str(last_day)] = total_deduction

        if month == 12:
            current_month_start = date(year + 1, 1, 1)
        else:
            current_month_start = date(year, month + 1, 1)

    return result
