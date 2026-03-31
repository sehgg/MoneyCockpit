"""Accounts router: full-page and HTMX-partial endpoints."""

from __future__ import annotations

import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, Form
from fastapi.requests import Request
from fastapi.responses import HTMLResponse

from moneycockpit.database import get_db
from moneycockpit.services import accounts as svc
from moneycockpit.templating import templates

router = APIRouter(prefix="/accounts", tags=["accounts"])

DbDep = Annotated[sqlite3.Connection, Depends(get_db)]


@router.get("", response_class=HTMLResponse)
def accounts_page(request: Request, db: DbDep) -> HTMLResponse:
    """Render the full accounts page."""
    return templates.TemplateResponse(
        request, "accounts/index.html", {"accounts": svc.list_accounts(db)}
    )


@router.get("/new", response_class=HTMLResponse)
def accounts_new_form(request: Request) -> HTMLResponse:
    """Return the create-account form fragment."""
    return templates.TemplateResponse(
        request, "accounts/partials/form.html", {"account": None, "error": None}
    )


@router.post("", response_class=HTMLResponse)
def accounts_create(
    request: Request,
    db: DbDep,
    name: Annotated[str, Form()],
) -> HTMLResponse:
    """Create an account and return the new table row (+ OOB form clear)."""
    try:
        account = svc.create_account(db, name)
    except sqlite3.IntegrityError:
        return templates.TemplateResponse(
            request,
            "accounts/partials/form.html",
            {"account": None, "error": f'Konto "{name}" existiert bereits.'},
        )
    return templates.TemplateResponse(
        request, "accounts/partials/row_oob.html", {"account": account}
    )


@router.get("/{account_id}/edit", response_class=HTMLResponse)
def accounts_edit_form(
    request: Request, account_id: int, db: DbDep
) -> HTMLResponse:
    """Return an inline edit-row fragment for the given account."""
    account = svc.get_account(db, account_id)
    if account is None:
        return HTMLResponse(status_code=404)
    return templates.TemplateResponse(
        request, "accounts/partials/edit_row.html", {"account": account, "error": None}
    )


@router.get("/{account_id}/view", response_class=HTMLResponse)
def accounts_view_row(
    request: Request, account_id: int, db: DbDep
) -> HTMLResponse:
    """Return the read-only row fragment (used to cancel an inline edit)."""
    account = svc.get_account(db, account_id)
    if account is None:
        return HTMLResponse(status_code=404)
    return templates.TemplateResponse(
        request, "accounts/partials/row.html", {"account": account}
    )


@router.put("/{account_id}", response_class=HTMLResponse)
def accounts_update(
    request: Request,
    account_id: int,
    db: DbDep,
    name: Annotated[str, Form()],
) -> HTMLResponse:
    """Update an account name and return the updated row fragment."""
    try:
        account = svc.update_account(db, account_id, name)
    except sqlite3.IntegrityError:
        original = svc.get_account(db, account_id)
        return templates.TemplateResponse(
            request,
            "accounts/partials/edit_row.html",
            {"account": original, "error": f'Name "{name}" ist bereits vergeben.'},
        )
    if account is None:
        return HTMLResponse(status_code=404)
    return templates.TemplateResponse(
        request, "accounts/partials/row.html", {"account": account}
    )


@router.delete("/{account_id}", response_class=HTMLResponse)
def accounts_delete(
    request: Request, account_id: int, db: DbDep
) -> HTMLResponse:
    """Delete an account. Returns empty content (HTMX removes the row)."""
    try:
        svc.delete_account(db, account_id)
    except sqlite3.IntegrityError:
        account = svc.get_account(db, account_id)
        return templates.TemplateResponse(
            request,
            "accounts/partials/row.html",
            {"account": account, "error": "Konto hat noch Transaktionen und kann nicht gelöscht werden."},
        )
    return HTMLResponse(content="")
