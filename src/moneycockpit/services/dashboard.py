"""Dashboard aggregation service: KPIs, balance timeline, chart data."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date, timedelta

from moneycockpit.models.budget import BudgetProgress
from moneycockpit.services import budgets as budget_svc
from moneycockpit.services import recurring_transactions as recurring_svc

_MONTHS_DE = [
    "Januar",
    "Februar",
    "März",
    "April",
    "Mai",
    "Juni",
    "Juli",
    "August",
    "September",
    "Oktober",
    "November",
    "Dezember",
]


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------


@dataclass
class BalanceChartData:
    """Daily running balance data for the line chart."""

    labels: list[str]  # ISO date strings
    overall: list[float]  # cumulative overall balance per day
    by_account: dict[str, list[float]]  # per-account cumulative balances
    trend: list[float]  # linear regression over overall


@dataclass
class DashboardData:
    """All data required to render the dashboard."""

    period: str  # "week" | "month" | "quarter" | "year"
    period_label: str  # human-readable label shown in the UI
    date_from: date
    date_to: date
    year: int
    month: int

    # KPI cards
    total_income: float
    total_expenses: float
    net_change: float
    closing_balance: float  # overall balance at period end

    # Charts
    balance: BalanceChartData
    category_labels: list[str]
    category_amounts: list[float]
    category_colors: list[str]
    expense_account_labels: list[str]
    expense_account_amounts: list[float]

    # Period navigation
    prev_year: int
    prev_month: int
    next_year: int
    next_month: int

    # Budgets
    budget_progress: list[BudgetProgress]


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def get_dashboard(
    conn: sqlite3.Connection,
    period: str = "month",
    year: int | None = None,
    month: int | None = None,
) -> DashboardData:
    """Build all data required for the dashboard page.

    Args:
        conn: An open database connection.
        period: One of "week", "month", "quarter", "year".
        year: Reference year (defaults to today's year).
        month: Reference month 1-12 (defaults to today's month).

    Returns:
        DashboardData dataclass with KPIs, chart data, and navigation params.
    """
    today = date.today()
    year = year or today.year
    month = month or today.month

    date_from, date_to = _period_bounds(period, year, month)
    period_label = _period_label(period, date_from, year, month)

    total_income, total_expenses = _period_totals(conn, date_from, date_to)
    balance = _balance_timeline(conn, date_from, date_to)
    closing_balance = _actual_balance_today(conn)

    cat_labels, cat_amounts, cat_colors = _expenses_by_category(conn, date_from, date_to)
    acc_labels, acc_amounts = _expenses_by_account(conn, date_from, date_to)
    budget_progress = budget_svc.get_budgets_progress(conn, date_from, date_to, period)

    prev_year, prev_month, next_year, next_month = _nav_params(period, year, month)

    return DashboardData(
        period=period,
        period_label=period_label,
        date_from=date_from,
        date_to=date_to,
        year=year,
        month=month,
        total_income=round(total_income, 2),
        total_expenses=round(total_expenses, 2),
        net_change=round(total_income - total_expenses, 2),
        closing_balance=round(closing_balance, 2),
        balance=balance,
        category_labels=cat_labels,
        category_amounts=cat_amounts,
        category_colors=cat_colors,
        expense_account_labels=acc_labels,
        expense_account_amounts=acc_amounts,
        prev_year=prev_year,
        prev_month=prev_month,
        next_year=next_year,
        next_month=next_month,
        budget_progress=budget_progress,
    )


# ---------------------------------------------------------------------------
# Period helpers
# ---------------------------------------------------------------------------


def _period_bounds(period: str, year: int, month: int) -> tuple[date, date]:
    """Return (date_from, date_to) for the given period.

    Args:
        period: "week", "month", "quarter", or "year".
        year: Reference year.
        month: Reference month (1-12).

    Returns:
        Inclusive date range as a tuple.
    """
    today = date.today()

    if period == "week":
        start = today - timedelta(days=today.weekday())
        return start, start + timedelta(days=6)

    if period == "month":
        start = date(year, month, 1)
        next_start = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
        return start, next_start - timedelta(days=1)

    if period == "quarter":
        q_start_month = ((month - 1) // 3) * 3 + 1
        start = date(year, q_start_month, 1)
        q_end_month = q_start_month + 2
        if q_end_month == 12:
            end = date(year, 12, 31)
        else:
            end = date(year, q_end_month + 1, 1) - timedelta(days=1)
        return start, end

    # year
    return date(year, 1, 1), date(year, 12, 31)


def _period_label(period: str, date_from: date, year: int, month: int) -> str:
    if period == "week":
        iso_week = date_from.isocalendar()[1]
        return f"KW\u00a0{iso_week}"
    if period == "month":
        return f"{_MONTHS_DE[month - 1]} {year}"
    if period == "quarter":
        q = ((month - 1) // 3) + 1
        return f"Q{q}\u00a0{year}"
    return str(year)


def _nav_params(period: str, year: int, month: int) -> tuple[int, int, int, int]:
    """Return (prev_year, prev_month, next_year, next_month) for navigation links.

    Args:
        period: Current period type.
        year: Current year.
        month: Current month.

    Returns:
        Four ints representing the previous and next period parameters.
    """
    if period == "month":
        prev = (year - 1, 12) if month == 1 else (year, month - 1)
        nxt = (year + 1, 1) if month == 12 else (year, month + 1)
        return prev[0], prev[1], nxt[0], nxt[1]

    if period == "quarter":
        q = (month - 1) // 3 + 1
        prev_q = q - 1 if q > 1 else 4
        prev_y = year if q > 1 else year - 1
        next_q = q + 1 if q < 4 else 1
        next_y = year if q < 4 else year + 1
        return prev_y, (prev_q - 1) * 3 + 1, next_y, (next_q - 1) * 3 + 1

    # year and week: navigate by year
    return year - 1, month, year + 1, month


# ---------------------------------------------------------------------------
# DB queries
# ---------------------------------------------------------------------------


def _actual_balance_today(conn: sqlite3.Connection) -> float:
    """Return the real overall balance across all accounts as of today.

    Args:
        conn: An open database connection.

    Returns:
        Sum of all account balances based on transactions up to and including today.
    """
    today = date.today()
    row = conn.execute(
        """
        SELECT COALESCE(SUM(delta), 0.0) AS balance
        FROM (
            SELECT CASE WHEN type = 'income' THEN amount ELSE -amount END AS delta
            FROM transactions
            WHERE type IN ('income', 'expense') AND date <= ?
            UNION ALL
            SELECT -amount
            FROM transactions
            WHERE type = 'transfer' AND date <= ?
            UNION ALL
            SELECT amount
            FROM transactions
            WHERE type = 'transfer' AND to_account_id IS NOT NULL AND date <= ?
        )
        """,
        (str(today), str(today), str(today)),
    ).fetchone()
    return float(row["balance"]) if row else 0.0


def _period_totals(conn: sqlite3.Connection, date_from: date, date_to: date) -> tuple[float, float]:
    """Return (total_income, total_expenses) for the period.

    Args:
        conn: An open database connection.
        date_from: Period start (inclusive).
        date_to: Period end (inclusive).

    Returns:
        Tuple of (income, expenses) as floats.
    """
    row = conn.execute(
        """
        SELECT
            COALESCE(SUM(CASE WHEN type='income'  THEN amount ELSE 0 END), 0) AS income,
            COALESCE(SUM(CASE WHEN type='expense' THEN amount ELSE 0 END), 0) AS expenses
        FROM transactions
        WHERE date >= ? AND date <= ?
        """,
        (str(date_from), str(date_to)),
    ).fetchone()
    return row["income"], row["expenses"]


def _balance_timeline(conn: sqlite3.Connection, date_from: date, date_to: date) -> BalanceChartData:
    """Build daily running balance per account and overall with a trendline.

    The running balance on each day equals the opening balance (all transactions
    before date_from) plus all transactions up to and including that day.

    Args:
        conn: An open database connection.
        date_from: Period start (inclusive).
        date_to: Period end (inclusive).

    Returns:
        BalanceChartData with labels, per-account series, overall series, and trend.
    """
    # Opening balances before the period.
    # Transfers are handled as a debit from account_id and a credit to to_account_id
    # so that per-account balances stay accurate.
    opening_rows = conn.execute(
        """
        SELECT a.id, a.name, COALESCE(SUM(delta), 0) AS balance
        FROM accounts a
        LEFT JOIN (
            SELECT account_id AS aid,
                   CASE WHEN type='income' THEN amount ELSE -amount END AS delta
            FROM transactions
            WHERE type IN ('income', 'expense') AND date < ?
            UNION ALL
            SELECT account_id, -amount
            FROM transactions
            WHERE type = 'transfer' AND date < ?
            UNION ALL
            SELECT to_account_id, amount
            FROM transactions
            WHERE type = 'transfer' AND to_account_id IS NOT NULL AND date < ?
        ) tx ON tx.aid = a.id
        GROUP BY a.id, a.name
        ORDER BY a.name COLLATE NOCASE
        """,
        (str(date_from), str(date_from), str(date_from)),
    ).fetchall()

    account_ids = [r["id"] for r in opening_rows]
    account_names = [r["name"] for r in opening_rows]
    running: dict[int, float] = {r["id"]: r["balance"] for r in opening_rows}

    # Daily deltas within the period
    delta_rows = conn.execute(
        """
        SELECT date, account_id, SUM(delta) AS delta
        FROM (
            SELECT date, account_id,
                   CASE WHEN type='income' THEN amount ELSE -amount END AS delta
            FROM transactions
            WHERE type IN ('income', 'expense') AND date >= ? AND date <= ?
            UNION ALL
            SELECT date, account_id, -amount
            FROM transactions
            WHERE type = 'transfer' AND date >= ? AND date <= ?
            UNION ALL
            SELECT date, to_account_id, amount
            FROM transactions
            WHERE type = 'transfer' AND to_account_id IS NOT NULL AND date >= ? AND date <= ?
        ) sub
        GROUP BY date, account_id
        """,
        (str(date_from), str(date_to), str(date_from), str(date_to), str(date_from), str(date_to)),
    ).fetchall()

    deltas: dict[str, dict[int, float]] = {}
    for row in delta_rows:
        deltas.setdefault(row["date"], {})[row["account_id"]] = row["delta"]

    # Projected deltas for future dates from recurring transactions
    projected = recurring_svc.get_projected_deltas(conn, date_from, date_to)
    today = date.today()

    # When the period is entirely in the future, projected recurring transactions
    # in the gap [today+1, date_from-1] are missing from the opening balance.
    # Sum them in so the chart starts from the correct projected balance.
    gap_start = today + timedelta(days=1)
    if date_from > gap_start:
        gap_projected = recurring_svc.get_projected_deltas(
            conn, gap_start, date_from - timedelta(days=1)
        )
        for _day_proj in gap_projected.values():
            for aid, delta in _day_proj.items():
                if aid in running:
                    running[aid] += delta

    # Budget projections: deduct remaining (unspent) budget at the last day of each
    # current/future month. This only affects the overall total, not individual accounts.
    budget_projections = budget_svc.get_budget_projections(conn, date_from, date_to)

    # Gap budget deductions (months whose last day falls between tomorrow and date_from-1)
    # must be applied as an opening offset to the overall total.
    budget_total_deducted = 0.0
    if date_from > gap_start:
        gap_budget = budget_svc.get_budget_projections(
            conn, gap_start, date_from - timedelta(days=1)
        )
        budget_total_deducted = sum(gap_budget.values())

    # Build time series day by day
    labels: list[str] = []
    by_account: dict[str, list[float]] = {name: [] for name in account_names}
    overall: list[float] = []

    current = date_from
    while current <= date_to:
        date_str = str(current)
        labels.append(date_str)
        day_deltas = deltas.get(date_str, {})
        if current > today:
            proj_day = projected.get(date_str, {})
            if proj_day:
                day_deltas = {**day_deltas}
                for aid, delta in proj_day.items():
                    day_deltas[aid] = day_deltas.get(aid, 0.0) + delta
        for aid, aname in zip(account_ids, account_names):
            running[aid] += day_deltas.get(aid, 0.0)
            by_account[aname].append(round(running[aid], 2))
        budget_total_deducted += budget_projections.get(date_str, 0.0)
        overall.append(round(sum(running[aid] for aid in account_ids) - budget_total_deducted, 2))
        current += timedelta(days=1)

    # Linear regression for trendline
    x = list(range(len(overall)))
    slope, intercept = _linear_regression(x, overall)
    trend = [round(slope * xi + intercept, 2) for xi in x]

    return BalanceChartData(
        labels=labels,
        overall=overall,
        by_account=by_account,
        trend=trend,
    )


def _expenses_by_category(
    conn: sqlite3.Connection, date_from: date, date_to: date
) -> tuple[list[str], list[float], list[str]]:
    """Return expense totals grouped by category for bar chart.

    Args:
        conn: An open database connection.
        date_from: Period start (inclusive).
        date_to: Period end (inclusive).

    Returns:
        Tuple of (labels, amounts, colors), each a list ordered by amount descending.
    """
    rows = conn.execute(
        """
        SELECT c.name, c.color, COALESCE(SUM(t.amount), 0) AS total
        FROM transactions t
        JOIN categories c ON c.id = t.category_id
        WHERE t.type = 'expense' AND t.date >= ? AND t.date <= ?
        GROUP BY t.category_id
        ORDER BY total DESC
        """,
        (str(date_from), str(date_to)),
    ).fetchall()

    # Include uncategorised if any
    uncat = conn.execute(
        """
        SELECT COALESCE(SUM(amount), 0) AS total
        FROM transactions
        WHERE type = 'expense' AND category_id IS NULL AND date >= ? AND date <= ?
        """,
        (str(date_from), str(date_to)),
    ).fetchone()["total"]

    labels = [r["name"] for r in rows]
    amounts = [round(r["total"], 2) for r in rows]
    colors = [r["color"] for r in rows]

    if uncat > 0:
        labels.append("Unkategorisiert")
        amounts.append(round(uncat, 2))
        colors.append("#9E9E9E")

    return labels, amounts, colors


def _expenses_by_account(
    conn: sqlite3.Connection, date_from: date, date_to: date
) -> tuple[list[str], list[float]]:
    """Return expense totals grouped by account for bar chart.

    Args:
        conn: An open database connection.
        date_from: Period start (inclusive).
        date_to: Period end (inclusive).

    Returns:
        Tuple of (labels, amounts) ordered by amount descending.
    """
    rows = conn.execute(
        """
        SELECT a.name, COALESCE(SUM(t.amount), 0) AS total
        FROM transactions t
        JOIN accounts a ON a.id = t.account_id
        WHERE t.type = 'expense' AND t.date >= ? AND t.date <= ?
        GROUP BY t.account_id
        ORDER BY total DESC
        """,
        (str(date_from), str(date_to)),
    ).fetchall()
    return [r["name"] for r in rows], [round(r["total"], 2) for r in rows]


# ---------------------------------------------------------------------------
# Math helpers
# ---------------------------------------------------------------------------


def _linear_regression(x: list[float], y: list[float]) -> tuple[float, float]:
    """Compute slope and intercept of the least-squares regression line.

    Args:
        x: x values.
        y: y values (same length as x).

    Returns:
        Tuple (slope, intercept). Returns (0, mean_y) for degenerate inputs.
    """
    n = len(x)
    if n < 2:
        return 0.0, (y[0] if y else 0.0)
    sum_x = sum(x)
    sum_y = sum(y)
    sum_xy = sum(xi * yi for xi, yi in zip(x, y))
    sum_x2 = sum(xi * xi for xi in x)
    denom = n * sum_x2 - sum_x**2
    if denom == 0:
        return 0.0, sum_y / n
    slope = (n * sum_xy - sum_x * sum_y) / denom
    intercept = (sum_y - slope * sum_x) / n
    return slope, intercept
