"""Recurring transactions router: full-page and HTMX-partial endpoints."""

from __future__ import annotations

import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, Form
from fastapi.requests import Request
from fastapi.responses import HTMLResponse

from moneycockpit.database import get_db
from moneycockpit.services import accounts as accounts_svc
from moneycockpit.services import categories as categories_svc
from moneycockpit.services import recurring_transactions as svc
from moneycockpit.templating import templates

router = APIRouter(prefix="/recurring-transactions", tags=["recurring-transactions"])

DbDep = Annotated[sqlite3.Connection, Depends(get_db)]


def _page_ctx(db: sqlite3.Connection) -> dict:
    return {
        "recurring_transactions": svc.list_recurring_transactions(db),
        "accounts": accounts_svc.list_accounts(db),
        "categories": categories_svc.list_categories(db),
    }


@router.get("", response_class=HTMLResponse)
def recurring_page(request: Request, db: DbDep) -> HTMLResponse:
    """Render the full recurring transactions page."""
    return templates.TemplateResponse(
        request, "recurring_transactions/index.html", _page_ctx(db)
    )


@router.get("/new", response_class=HTMLResponse)
def recurring_new_form(request: Request, db: DbDep) -> HTMLResponse:
    """Return the create form fragment."""
    return templates.TemplateResponse(
        request,
        "recurring_transactions/partials/form.html",
        {
            "rt": None,
            "accounts": accounts_svc.list_accounts(db),
            "categories": categories_svc.list_categories(db),
            "error": None,
        },
    )


@router.post("", response_class=HTMLResponse)
def recurring_create(
    request: Request,
    db: DbDep,
    name: Annotated[str, Form()],
    type_: Annotated[str, Form(alias="type")],
    amount: Annotated[float, Form()],
    account_id: Annotated[int, Form()],
    recurrence: Annotated[str, Form()],
    next_date: Annotated[str, Form()],
    start_date: Annotated[str, Form()],
    to_account_id: Annotated[str, Form()] = "",
    category_id: Annotated[str, Form()] = "",
    end_date: Annotated[str, Form()] = "",
) -> HTMLResponse:
    """Create a recurring transaction and return the new row (+ OOB form clear)."""
    rt = svc.create_recurring_transaction(
        db,
        name=name,
        type_=type_,
        amount=amount,
        account_id=account_id,
        to_account_id=int(to_account_id) if to_account_id.strip() else None,
        category_id=int(category_id) if category_id.strip() else None,
        recurrence=recurrence,
        next_date=next_date,
        start_date=start_date,
        end_date=end_date.strip() or None,
    )
    return templates.TemplateResponse(
        request, "recurring_transactions/partials/row_oob.html", {"rt": rt}
    )


@router.get("/{rt_id}/edit", response_class=HTMLResponse)
def recurring_edit_form(request: Request, rt_id: int, db: DbDep) -> HTMLResponse:
    """Return the edit form fragment for the given recurring transaction."""
    rt = svc.get_recurring_transaction(db, rt_id)
    if rt is None:
        return HTMLResponse(status_code=404)
    return templates.TemplateResponse(
        request,
        "recurring_transactions/partials/form.html",
        {
            "rt": rt,
            "accounts": accounts_svc.list_accounts(db),
            "categories": categories_svc.list_categories(db),
            "error": None,
        },
    )


@router.put("/{rt_id}", response_class=HTMLResponse)
def recurring_update(
    request: Request,
    rt_id: int,
    db: DbDep,
    name: Annotated[str, Form()],
    type_: Annotated[str, Form(alias="type")],
    amount: Annotated[float, Form()],
    account_id: Annotated[int, Form()],
    recurrence: Annotated[str, Form()],
    next_date: Annotated[str, Form()],
    start_date: Annotated[str, Form()],
    to_account_id: Annotated[str, Form()] = "",
    category_id: Annotated[str, Form()] = "",
    end_date: Annotated[str, Form()] = "",
) -> HTMLResponse:
    """Update a recurring transaction and return the updated row (+ OOB form clear)."""
    rt = svc.update_recurring_transaction(
        db,
        rt_id,
        name=name,
        type_=type_,
        amount=amount,
        account_id=account_id,
        to_account_id=int(to_account_id) if to_account_id.strip() else None,
        category_id=int(category_id) if category_id.strip() else None,
        recurrence=recurrence,
        next_date=next_date,
        start_date=start_date,
        end_date=end_date.strip() or None,
    )
    if rt is None:
        return HTMLResponse(status_code=404)
    return templates.TemplateResponse(
        request,
        "recurring_transactions/partials/row_oob.html",
        {"rt": rt, "is_update": True},
    )


@router.delete("/{rt_id}", response_class=HTMLResponse)
def recurring_delete(request: Request, rt_id: int, db: DbDep) -> HTMLResponse:
    """Delete a recurring transaction. Returns empty content (HTMX removes the row)."""
    svc.delete_recurring_transaction(db, rt_id)
    return HTMLResponse(content="")
