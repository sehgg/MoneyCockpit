"""Dashboard router."""

from __future__ import annotations

import dataclasses
import sqlite3
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from fastapi.requests import Request
from fastapi.responses import HTMLResponse

from moneycockpit.database import get_db
from moneycockpit.services import dashboard as svc
from moneycockpit.templating import templates

router = APIRouter(tags=["dashboard"])

DbDep = Annotated[sqlite3.Connection, Depends(get_db)]


@router.get("/dashboard", response_class=HTMLResponse)
def dashboard_page(
    request: Request,
    db: DbDep,
    period: Annotated[str, Query()] = "month",
    year: Annotated[int | None, Query()] = None,
    month: Annotated[int | None, Query()] = None,
) -> HTMLResponse:
    """Render the dashboard with KPI cards, balance chart, and expense breakdowns.

    Args:
        request: FastAPI request object.
        db: Database connection (injected).
        period: Time period - one of "week", "month", "quarter", "year".
        year: Reference year (defaults to current year).
        month: Reference month 1-12 (defaults to current month).

    Returns:
        Rendered HTML response.
    """
    today = date.today()
    data = svc.get_dashboard(
        db,
        period=period,
        year=year or today.year,
        month=month or today.month,
    )

    # Convert BalanceChartData to a plain dict for Jinja2 | tojson
    balance_dict = dataclasses.asdict(data.balance)

    return templates.TemplateResponse(
        request,
        "dashboard/index.html",
        {
            "data": data,
            "balance_dict": balance_dict,
            "category_dict": {
                "labels": data.category_labels,
                "amounts": data.category_amounts,
                "colors": data.category_colors,
            },
            "account_dict": {
                "labels": data.expense_account_labels,
                "amounts": data.expense_account_amounts,
            },
        },
    )
