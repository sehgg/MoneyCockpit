"""Budgets router: full-page and HTMX-partial endpoints."""

from __future__ import annotations

import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, Form
from fastapi.requests import Request
from fastapi.responses import HTMLResponse

from moneycockpit.database import get_db
from moneycockpit.services import budgets as svc
from moneycockpit.services import categories as cat_svc
from moneycockpit.templating import templates

router = APIRouter(prefix="/budgets", tags=["budgets"])

DbDep = Annotated[sqlite3.Connection, Depends(get_db)]


@router.get("", response_class=HTMLResponse)
def budgets_page(request: Request, db: DbDep) -> HTMLResponse:
    """Render the full budgets page."""
    return templates.TemplateResponse(
        request,
        "budgets/index.html",
        {
            "budgets": svc.list_budgets(db),
            "categories": cat_svc.list_categories(db),
        },
    )


@router.get("/new", response_class=HTMLResponse)
def budgets_new_form(request: Request, db: DbDep) -> HTMLResponse:
    """Return the create-budget form fragment."""
    return templates.TemplateResponse(
        request,
        "budgets/partials/form.html",
        {
            "budget": None,
            "categories": cat_svc.list_categories(db),
            "error": None,
        },
    )


@router.post("", response_class=HTMLResponse)
async def budgets_create(
    request: Request,
    db: DbDep,
    name: Annotated[str, Form()],
    monthly_limit: Annotated[float, Form()],
) -> HTMLResponse:
    """Create a budget and return the new card (+ OOB form clear)."""
    form_data = await request.form()
    category_ids = [int(v) for v in form_data.getlist("category_ids")]
    try:
        budget = svc.create_budget(db, name, monthly_limit, category_ids)
    except sqlite3.IntegrityError:
        return templates.TemplateResponse(
            request,
            "budgets/partials/form.html",
            {
                "budget": None,
                "categories": cat_svc.list_categories(db),
                "error": f'Budget "{name}" existiert bereits.',
            },
        )
    return templates.TemplateResponse(
        request,
        "budgets/partials/card_oob.html",
        {"budget": budget},
    )


@router.get("/{budget_id}/edit", response_class=HTMLResponse)
def budgets_edit_form(request: Request, budget_id: int, db: DbDep) -> HTMLResponse:
    """Return the edit-budget form fragment for the given budget."""
    budget = svc.get_budget(db, budget_id)
    if budget is None:
        return HTMLResponse(status_code=404)
    return templates.TemplateResponse(
        request,
        "budgets/partials/form.html",
        {
            "budget": budget,
            "categories": cat_svc.list_categories(db),
            "error": None,
        },
    )


@router.put("/{budget_id}", response_class=HTMLResponse)
async def budgets_update(
    request: Request,
    budget_id: int,
    db: DbDep,
    name: Annotated[str, Form()],
    monthly_limit: Annotated[float, Form()],
) -> HTMLResponse:
    """Update a budget and return the updated card (+ OOB form clear)."""
    form_data = await request.form()
    category_ids = [int(v) for v in form_data.getlist("category_ids")]
    try:
        budget = svc.update_budget(db, budget_id, name, monthly_limit, category_ids)
    except sqlite3.IntegrityError:
        original = svc.get_budget(db, budget_id)
        return templates.TemplateResponse(
            request,
            "budgets/partials/form.html",
            {
                "budget": original,
                "categories": cat_svc.list_categories(db),
                "error": f'Name "{name}" ist bereits vergeben.',
            },
        )
    if budget is None:
        return HTMLResponse(status_code=404)
    return templates.TemplateResponse(
        request,
        "budgets/partials/card_oob.html",
        {"budget": budget, "is_update": True},
    )


@router.delete("/{budget_id}", response_class=HTMLResponse)
def budgets_delete(request: Request, budget_id: int, db: DbDep) -> HTMLResponse:
    """Delete a budget. Returns empty content (HTMX removes the card)."""
    svc.delete_budget(db, budget_id)
    return HTMLResponse(content="")
