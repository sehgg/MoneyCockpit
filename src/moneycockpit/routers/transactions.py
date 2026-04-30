"""Transactions router: full-page and HTMX-partial endpoints."""

from __future__ import annotations

import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, Form, Query
from fastapi.requests import Request
from fastapi.responses import HTMLResponse, RedirectResponse

from moneycockpit.database import get_db
from moneycockpit.services import accounts as accounts_svc
from moneycockpit.services import categories as categories_svc
from moneycockpit.services import recurring_transactions as recurring_svc
from moneycockpit.services import transactions as svc
from moneycockpit.templating import templates

router = APIRouter(prefix="/transactions", tags=["transactions"])

DbDep = Annotated[sqlite3.Connection, Depends(get_db)]


def _form_ctx(db: sqlite3.Connection) -> dict:
    """Return context data needed to render the transaction form selects."""
    return {
        "accounts": accounts_svc.list_accounts(db),
        "categories": categories_svc.list_categories(db),
    }


@router.get("", response_class=HTMLResponse)
def transactions_page(
    request: Request,
    db: DbDep,
    account_id: Annotated[int | None, Query()] = None,
    type_filter: Annotated[str | None, Query()] = None,
    date_from: Annotated[str | None, Query()] = None,
    date_to: Annotated[str | None, Query()] = None,
) -> HTMLResponse:
    """Render the full transactions page with optional filters."""
    transactions = svc.list_transactions(
        db,
        account_id=account_id,
        type_filter=type_filter,
        date_from=date_from,
        date_to=date_to,
    )
    ctx = _form_ctx(db)
    ctx.update(
        {
            "transactions": transactions,
            "filter_account_id": account_id,
            "filter_type": type_filter,
            "filter_date_from": date_from or "",
            "filter_date_to": date_to or "",
        }
    )
    return templates.TemplateResponse(request, "transactions/index.html", ctx)


@router.get("/new", response_class=HTMLResponse)
def transactions_new_form(request: Request, db: DbDep) -> HTMLResponse:
    """Return the create-transaction form fragment."""
    ctx = _form_ctx(db)
    ctx.update({"transaction": None, "error": None})
    return templates.TemplateResponse(request, "transactions/partials/form.html", ctx)


@router.post("", response_class=HTMLResponse)
def transactions_create(
    request: Request,
    db: DbDep,
    account_id: Annotated[int, Form()],
    type_: Annotated[str, Form(alias="type")],
    amount: Annotated[float, Form()],
    date: Annotated[str, Form()],
    to_account_id: Annotated[int | None, Form()] = None,
    category_id: Annotated[int | None, Form()] = None,
    description: Annotated[str | None, Form()] = None,
) -> HTMLResponse:
    """Create a transaction and return the new row (+ OOB form clear)."""
    tx = svc.create_transaction(
        db,
        account_id=account_id,
        type_=type_,
        amount=amount,
        date=date,
        to_account_id=to_account_id or None,
        category_id=category_id or None,
        description=description or None,
    )
    return templates.TemplateResponse(
        request, "transactions/partials/row_oob.html", {"transaction": tx}
    )


@router.get("/{transaction_id}", response_class=HTMLResponse)
def transactions_row(request: Request, transaction_id: int, db: DbDep) -> HTMLResponse:
    """Return the display row fragment for a single transaction (used by cancel)."""
    tx = svc.get_transaction(db, transaction_id)
    if tx is None:
        return HTMLResponse(status_code=404)
    return templates.TemplateResponse(request, "transactions/partials/row.html", {"tx": tx})


@router.get("/{transaction_id}/edit", response_class=HTMLResponse)
def transactions_edit_form(request: Request, transaction_id: int, db: DbDep) -> HTMLResponse:
    """Return the inline edit row fragment for a single transaction."""
    tx = svc.get_transaction(db, transaction_id)
    if tx is None:
        return HTMLResponse(status_code=404)
    ctx = _form_ctx(db)
    ctx["tx"] = tx
    return templates.TemplateResponse(request, "transactions/partials/edit_modal.html", ctx)


@router.put("/{transaction_id}", response_class=HTMLResponse)
def transactions_update(
    request: Request,
    transaction_id: int,
    db: DbDep,
    account_id: Annotated[int, Form()],
    type_: Annotated[str, Form(alias="type")],
    amount: Annotated[float, Form()],
    date: Annotated[str, Form()],
    to_account_id: Annotated[int | None, Form()] = None,
    category_id: Annotated[int | None, Form()] = None,
    description: Annotated[str | None, Form()] = None,
) -> HTMLResponse:
    """Update a transaction and return the updated display row."""
    tx = svc.update_transaction(
        db,
        transaction_id,
        account_id=account_id,
        type_=type_,
        amount=amount,
        date=date,
        to_account_id=to_account_id or None,
        category_id=category_id or None,
        description=description or None,
    )
    if tx is None:
        return HTMLResponse(status_code=404)
    return templates.TemplateResponse(
        request,
        "transactions/partials/row.html",
        {"tx": tx},
    )


@router.get("/{transaction_id}/to-recurring", response_class=HTMLResponse)
def transactions_to_recurring_form(
    request: Request, transaction_id: int, db: DbDep
) -> HTMLResponse:
    """Return the convert-to-recurring form fragment for a transaction."""
    tx = svc.get_transaction(db, transaction_id)
    if tx is None:
        return HTMLResponse(status_code=404)
    return templates.TemplateResponse(
        request,
        "transactions/partials/to_recurring_modal.html",
        {
            "tx": tx,
            "accounts": accounts_svc.list_accounts(db),
            "categories": categories_svc.list_categories(db),
        },
    )


@router.post("/{transaction_id}/to-recurring", response_class=HTMLResponse)
def transactions_convert_to_recurring(
    request: Request,
    transaction_id: int,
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
    """Create a recurring transaction from a transaction and link it."""
    if svc.get_transaction(db, transaction_id) is None:
        return HTMLResponse(status_code=404)
    rt = recurring_svc.create_recurring_transaction(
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
    svc.link_transaction_to_recurring(db, transaction_id, rt.id)
    db.commit()
    return HTMLResponse(content="")


@router.delete("/{transaction_id}", response_class=HTMLResponse)
def transactions_delete(request: Request, transaction_id: int, db: DbDep) -> HTMLResponse:
    """Delete a transaction. Returns empty content (HTMX removes the row)."""
    svc.delete_transaction(db, transaction_id)
    return HTMLResponse(content="")


@router.post("/bulk-delete")
def transactions_bulk_delete(
    db: DbDep,
    ids: Annotated[list[int] | None, Form()] = None,
) -> RedirectResponse:
    """Delete multiple transactions and redirect back to the transactions page."""
    svc.bulk_delete_transactions(db, ids or [])
    return RedirectResponse(url="/transactions", status_code=303)
