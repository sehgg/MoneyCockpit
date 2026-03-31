"""Tests for the dashboard service: math, period logic, and aggregation."""

from __future__ import annotations

import sqlite3
from datetime import date

import pytest

from moneycockpit.services.dashboard import (
    _balance_timeline,
    _expenses_by_account,
    _expenses_by_category,
    _linear_regression,
    _nav_params,
    _period_bounds,
    _period_label,
    _period_totals,
    get_dashboard,
)


# ---------------------------------------------------------------------------
# Linear regression
# ---------------------------------------------------------------------------


class TestLinearRegression:
    def test_perfect_slope_up(self) -> None:
        x = [0.0, 1.0, 2.0, 3.0]
        y = [0.0, 1.0, 2.0, 3.0]
        slope, intercept = _linear_regression(x, y)
        assert abs(slope - 1.0) < 1e-9
        assert abs(intercept) < 1e-9

    def test_perfect_slope_down(self) -> None:
        x = [0.0, 1.0, 2.0]
        y = [6.0, 4.0, 2.0]
        slope, intercept = _linear_regression(x, y)
        assert abs(slope - (-2.0)) < 1e-9
        assert abs(intercept - 6.0) < 1e-9

    def test_horizontal_line(self) -> None:
        x = [0.0, 1.0, 2.0, 3.0]
        y = [5.0, 5.0, 5.0, 5.0]
        slope, intercept = _linear_regression(x, y)
        assert abs(slope) < 1e-9
        assert abs(intercept - 5.0) < 1e-9

    def test_single_point_returns_zero_slope(self) -> None:
        slope, intercept = _linear_regression([0.0], [42.0])
        assert slope == 0.0
        assert intercept == 42.0

    def test_empty_returns_zero(self) -> None:
        slope, intercept = _linear_regression([], [])
        assert slope == 0.0
        assert intercept == 0.0

    def test_all_same_x_returns_mean_intercept(self) -> None:
        x = [1.0, 1.0, 1.0]
        y = [2.0, 4.0, 6.0]
        slope, intercept = _linear_regression(x, y)
        assert slope == 0.0
        assert abs(intercept - 4.0) < 1e-9  # mean of y


# ---------------------------------------------------------------------------
# Period bounds
# ---------------------------------------------------------------------------


class TestPeriodBounds:
    def test_month_starts_on_first(self) -> None:
        start, end = _period_bounds("month", 2026, 3)
        assert start == date(2026, 3, 1)
        assert end == date(2026, 3, 31)

    def test_month_february_non_leap(self) -> None:
        start, end = _period_bounds("month", 2026, 2)
        assert end == date(2026, 2, 28)

    def test_month_february_leap_year(self) -> None:
        start, end = _period_bounds("month", 2024, 2)
        assert end == date(2024, 2, 29)

    def test_month_december_end_of_year(self) -> None:
        start, end = _period_bounds("month", 2026, 12)
        assert start == date(2026, 12, 1)
        assert end == date(2026, 12, 31)

    @pytest.mark.parametrize("month,expected_start,expected_end", [
        (1,  date(2026, 1, 1),  date(2026, 3, 31)),
        (4,  date(2026, 4, 1),  date(2026, 6, 30)),
        (7,  date(2026, 7, 1),  date(2026, 9, 30)),
        (10, date(2026, 10, 1), date(2026, 12, 31)),
    ])
    def test_quarter_bounds(
        self, month: int, expected_start: date, expected_end: date
    ) -> None:
        start, end = _period_bounds("quarter", 2026, month)
        assert start == expected_start
        assert end == expected_end

    def test_year_full_year(self) -> None:
        start, end = _period_bounds("year", 2026, 1)
        assert start == date(2026, 1, 1)
        assert end == date(2026, 12, 31)

    def test_week_is_monday_to_sunday(self) -> None:
        start, end = _period_bounds("week", 2026, 3)
        assert start.weekday() == 0  # Monday
        assert end.weekday() == 6    # Sunday
        assert (end - start).days == 6


# ---------------------------------------------------------------------------
# Period label
# ---------------------------------------------------------------------------


class TestPeriodLabel:
    def test_month_label_german(self) -> None:
        assert _period_label("month", date(2026, 3, 1), 2026, 3) == "März 2026"

    def test_quarter_label(self) -> None:
        assert "Q1" in _period_label("quarter", date(2026, 1, 1), 2026, 1)
        assert "Q4" in _period_label("quarter", date(2026, 10, 1), 2026, 10)

    def test_year_label(self) -> None:
        assert _period_label("year", date(2026, 1, 1), 2026, 1) == "2026"


# ---------------------------------------------------------------------------
# Navigation params
# ---------------------------------------------------------------------------


class TestNavParams:
    def test_month_previous_crosses_year(self) -> None:
        prev_y, prev_m, _, _ = _nav_params("month", 2026, 1)
        assert prev_y == 2025
        assert prev_m == 12

    def test_month_next_crosses_year(self) -> None:
        _, _, next_y, next_m = _nav_params("month", 2026, 12)
        assert next_y == 2027
        assert next_m == 1

    def test_month_mid_year(self) -> None:
        prev_y, prev_m, next_y, next_m = _nav_params("month", 2026, 6)
        assert (prev_y, prev_m) == (2026, 5)
        assert (next_y, next_m) == (2026, 7)

    def test_quarter_previous_crosses_year(self) -> None:
        prev_y, prev_m, _, _ = _nav_params("quarter", 2026, 1)
        assert prev_y == 2025
        assert prev_m == 10  # Q4 start month

    def test_quarter_next_crosses_year(self) -> None:
        _, _, next_y, next_m = _nav_params("quarter", 2026, 10)
        assert next_y == 2027
        assert next_m == 1

    def test_year_navigation(self) -> None:
        prev_y, _, next_y, _ = _nav_params("year", 2026, 1)
        assert prev_y == 2025
        assert next_y == 2027


# ---------------------------------------------------------------------------
# Period totals
# ---------------------------------------------------------------------------


class TestPeriodTotals:
    def test_empty_db_returns_zeros(self, conn: sqlite3.Connection) -> None:
        income, expenses = _period_totals(conn, date(2026, 3, 1), date(2026, 3, 31))
        assert income == 0.0
        assert expenses == 0.0

    def test_sums_correctly(self, conn: sqlite3.Connection) -> None:
        account_id = conn.execute("SELECT id FROM accounts LIMIT 1").fetchone()[0]
        conn.execute(
            "INSERT INTO transactions (account_id, type, amount, date) VALUES (?, 'income', 1000, '2026-03-01')",
            (account_id,),
        )
        conn.execute(
            "INSERT INTO transactions (account_id, type, amount, date) VALUES (?, 'expense', 200, '2026-03-15')",
            (account_id,),
        )
        conn.execute(
            "INSERT INTO transactions (account_id, type, amount, date) VALUES (?, 'expense', 50, '2026-04-01')",
            (account_id,),
        )
        conn.commit()
        income, expenses = _period_totals(conn, date(2026, 3, 1), date(2026, 3, 31))
        assert income == 1000.0
        assert expenses == 200.0  # April transaction excluded


# ---------------------------------------------------------------------------
# Balance timeline
# ---------------------------------------------------------------------------


class TestBalanceTimeline:
    def test_label_count_equals_days_in_period(self, conn: sqlite3.Connection) -> None:
        result = _balance_timeline(conn, date(2026, 3, 1), date(2026, 3, 31))
        assert len(result.labels) == 31

    def test_opening_balance_included(self, conn: sqlite3.Connection) -> None:
        account_id = conn.execute("SELECT id FROM accounts LIMIT 1").fetchone()[0]
        # Transaction before the period → should be part of opening balance
        conn.execute(
            "INSERT INTO transactions (account_id, type, amount, date) VALUES (?, 'income', 500, '2026-02-15')",
            (account_id,),
        )
        conn.commit()
        result = _balance_timeline(conn, date(2026, 3, 1), date(2026, 3, 31))
        # Opening balance 500 + no transactions in March → stays at 500
        assert result.overall[0] == 500.0
        assert result.overall[-1] == 500.0

    def test_running_balance_updates_on_expense(self, conn: sqlite3.Connection) -> None:
        account_id = conn.execute("SELECT id FROM accounts LIMIT 1").fetchone()[0]
        conn.execute(
            "INSERT INTO transactions (account_id, type, amount, date) VALUES (?, 'income', 1000, '2026-03-01')",
            (account_id,),
        )
        conn.execute(
            "INSERT INTO transactions (account_id, type, amount, date) VALUES (?, 'expense', 300, '2026-03-10')",
            (account_id,),
        )
        conn.commit()
        result = _balance_timeline(conn, date(2026, 3, 1), date(2026, 3, 31))
        # Day 1: +1000 → 1000; Day 10: -300 → 700; Day 31: still 700
        assert result.overall[0] == 1000.0
        assert result.overall[9] == 700.0   # index 9 = March 10
        assert result.overall[-1] == 700.0

    def test_trend_line_has_correct_length(self, conn: sqlite3.Connection) -> None:
        result = _balance_timeline(conn, date(2026, 3, 1), date(2026, 3, 31))
        assert len(result.trend) == len(result.labels)

    def test_by_account_keys_match_account_names(self, conn: sqlite3.Connection) -> None:
        result = _balance_timeline(conn, date(2026, 3, 1), date(2026, 3, 31))
        account_names = {
            r[0] for r in conn.execute("SELECT name FROM accounts").fetchall()
        }
        assert set(result.by_account.keys()) == account_names


# ---------------------------------------------------------------------------
# Expenses by category / account
# ---------------------------------------------------------------------------


class TestExpensesByCategory:
    def test_empty_returns_empty_lists(self, conn: sqlite3.Connection) -> None:
        labels, amounts, colors = _expenses_by_category(conn, date(2026, 3, 1), date(2026, 3, 31))
        assert labels == []
        assert amounts == []
        assert colors == []

    def test_groups_and_sums_by_category(self, conn: sqlite3.Connection) -> None:
        account_id = conn.execute("SELECT id FROM accounts LIMIT 1").fetchone()[0]
        cat_id = conn.execute("SELECT id FROM categories LIMIT 1").fetchone()[0]
        conn.execute(
            "INSERT INTO transactions (account_id, category_id, type, amount, date) VALUES (?, ?, 'expense', 50, '2026-03-01')",
            (account_id, cat_id),
        )
        conn.execute(
            "INSERT INTO transactions (account_id, category_id, type, amount, date) VALUES (?, ?, 'expense', 30, '2026-03-10')",
            (account_id, cat_id),
        )
        conn.commit()
        labels, amounts, colors = _expenses_by_category(conn, date(2026, 3, 1), date(2026, 3, 31))
        assert len(labels) == 1
        assert amounts[0] == 80.0

    def test_income_not_included(self, conn: sqlite3.Connection) -> None:
        account_id = conn.execute("SELECT id FROM accounts LIMIT 1").fetchone()[0]
        cat_id = conn.execute("SELECT id FROM categories LIMIT 1").fetchone()[0]
        conn.execute(
            "INSERT INTO transactions (account_id, category_id, type, amount, date) VALUES (?, ?, 'income', 1000, '2026-03-01')",
            (account_id, cat_id),
        )
        conn.commit()
        labels, amounts, _ = _expenses_by_category(conn, date(2026, 3, 1), date(2026, 3, 31))
        assert labels == []

    def test_uncategorised_expenses_appended(self, conn: sqlite3.Connection) -> None:
        account_id = conn.execute("SELECT id FROM accounts LIMIT 1").fetchone()[0]
        conn.execute(
            "INSERT INTO transactions (account_id, type, amount, date) VALUES (?, 'expense', 25, '2026-03-05')",
            (account_id,),
        )
        conn.commit()
        labels, amounts, _ = _expenses_by_category(conn, date(2026, 3, 1), date(2026, 3, 31))
        assert "Unkategorisiert" in labels
        idx = labels.index("Unkategorisiert")
        assert amounts[idx] == 25.0


class TestExpensesByAccount:
    def test_empty_returns_empty_lists(self, conn: sqlite3.Connection) -> None:
        labels, amounts = _expenses_by_account(conn, date(2026, 3, 1), date(2026, 3, 31))
        assert labels == []
        assert amounts == []

    def test_groups_by_account(self, conn: sqlite3.Connection) -> None:
        ids = [r[0] for r in conn.execute("SELECT id FROM accounts ORDER BY id").fetchall()]
        conn.execute(
            "INSERT INTO transactions (account_id, type, amount, date) VALUES (?, 'expense', 100, '2026-03-01')",
            (ids[0],),
        )
        conn.execute(
            "INSERT INTO transactions (account_id, type, amount, date) VALUES (?, 'expense', 50, '2026-03-01')",
            (ids[1],),
        )
        conn.commit()
        labels, amounts = _expenses_by_account(conn, date(2026, 3, 1), date(2026, 3, 31))
        assert len(labels) == 2
        assert amounts[0] >= amounts[1]  # ordered descending


# ---------------------------------------------------------------------------
# get_dashboard integration
# ---------------------------------------------------------------------------


class TestGetDashboard:
    def test_empty_db_returns_zero_kpis(self, conn: sqlite3.Connection) -> None:
        data = get_dashboard(conn, period="month", year=2026, month=3)
        assert data.total_income == 0.0
        assert data.total_expenses == 0.0
        assert data.net_change == 0.0
        assert data.closing_balance == 0.0

    def test_correct_kpis_with_data(self, conn: sqlite3.Connection) -> None:
        account_id = conn.execute("SELECT id FROM accounts LIMIT 1").fetchone()[0]
        conn.execute(
            "INSERT INTO transactions (account_id, type, amount, date) VALUES (?, 'income', 2000, '2026-03-01')",
            (account_id,),
        )
        conn.execute(
            "INSERT INTO transactions (account_id, type, amount, date) VALUES (?, 'expense', 500, '2026-03-15')",
            (account_id,),
        )
        conn.commit()
        data = get_dashboard(conn, period="month", year=2026, month=3)
        assert data.total_income == 2000.0
        assert data.total_expenses == 500.0
        assert data.net_change == 1500.0
        assert data.closing_balance == 1500.0

    def test_period_label_set(self, conn: sqlite3.Connection) -> None:
        data = get_dashboard(conn, period="month", year=2026, month=3)
        assert "März" in data.period_label

    def test_balance_labels_cover_full_month(self, conn: sqlite3.Connection) -> None:
        data = get_dashboard(conn, period="month", year=2026, month=3)
        assert len(data.balance.labels) == 31
        assert data.balance.labels[0] == "2026-03-01"
        assert data.balance.labels[-1] == "2026-03-31"

    def test_all_periods_render_without_error(self, conn: sqlite3.Connection) -> None:
        for period in ("week", "month", "quarter", "year"):
            data = get_dashboard(conn, period=period, year=2026, month=3)
            assert data.period == period


# ---------------------------------------------------------------------------
# Dashboard router
# ---------------------------------------------------------------------------


class TestDashboardRouter:
    def test_returns_200(self, client) -> None:
        assert client.get("/dashboard").status_code == 200

    def test_contains_kpi_labels(self, client) -> None:
        r = client.get("/dashboard")
        assert "Einnahmen" in r.text
        assert "Ausgaben" in r.text
        assert "Kontostand" in r.text

    def test_contains_chart_data_json(self, client) -> None:
        r = client.get("/dashboard")
        assert "BALANCE_DATA" in r.text
        assert "CATEGORY_DATA" in r.text

    def test_period_filter_params_accepted(self, client) -> None:
        for path in [
            "/dashboard?period=week",
            "/dashboard?period=month&year=2026&month=3",
            "/dashboard?period=quarter&year=2026&month=1",
            "/dashboard?period=year&year=2026",
        ]:
            assert client.get(path).status_code == 200

    def test_navigation_links_present_for_month(self, client) -> None:
        r = client.get("/dashboard?period=month&year=2026&month=3")
        assert "chevron-left" in r.text
        assert "chevron-right" in r.text
