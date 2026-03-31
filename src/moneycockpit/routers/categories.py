"""Categories router: full-page and HTMX-partial endpoints."""

from __future__ import annotations

import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, Form
from fastapi.requests import Request
from fastapi.responses import HTMLResponse

from moneycockpit.database import get_db
from moneycockpit.services import categories as svc
from moneycockpit.templating import templates

router = APIRouter(prefix="/categories", tags=["categories"])

DbDep = Annotated[sqlite3.Connection, Depends(get_db)]


def _page_ctx(db: sqlite3.Connection) -> dict:
    return {
        "categories": svc.list_categories(db),
        "icons": svc.list_icons(db),
    }


@router.get("", response_class=HTMLResponse)
def categories_page(request: Request, db: DbDep) -> HTMLResponse:
    """Render the full categories page."""
    return templates.TemplateResponse(
        request, "categories/index.html", _page_ctx(db)
    )


@router.get("/new", response_class=HTMLResponse)
def categories_new_form(request: Request, db: DbDep) -> HTMLResponse:
    """Return the create-category form fragment."""
    return templates.TemplateResponse(
        request,
        "categories/partials/form.html",
        {"category": None, "icons": svc.list_icons(db), "error": None},
    )


@router.post("", response_class=HTMLResponse)
def categories_create(
    request: Request,
    db: DbDep,
    name: Annotated[str, Form()],
    icon: Annotated[str, Form()],
    color: Annotated[str, Form()],
) -> HTMLResponse:
    """Create a category and return the new row (+ OOB form clear)."""
    try:
        category = svc.create_category(db, name, icon, color)
    except sqlite3.IntegrityError:
        return templates.TemplateResponse(
            request,
            "categories/partials/form.html",
            {
                "category": None,
                "icons": svc.list_icons(db),
                "error": f'Kategorie "{name}" existiert bereits.',
            },
        )
    return templates.TemplateResponse(
        request, "categories/partials/row_oob.html", {"category": category}
    )


@router.get("/{category_id}/edit", response_class=HTMLResponse)
def categories_edit_form(
    request: Request, category_id: int, db: DbDep
) -> HTMLResponse:
    """Return the edit-category form fragment for the given category."""
    category = svc.get_category(db, category_id)
    if category is None:
        return HTMLResponse(status_code=404)
    return templates.TemplateResponse(
        request,
        "categories/partials/form.html",
        {"category": category, "icons": svc.list_icons(db), "error": None},
    )


@router.put("/{category_id}", response_class=HTMLResponse)
def categories_update(
    request: Request,
    category_id: int,
    db: DbDep,
    name: Annotated[str, Form()],
    icon: Annotated[str, Form()],
    color: Annotated[str, Form()],
) -> HTMLResponse:
    """Update a category and return the updated row (+ OOB form clear)."""
    try:
        category = svc.update_category(db, category_id, name, icon, color)
    except sqlite3.IntegrityError:
        original = svc.get_category(db, category_id)
        return templates.TemplateResponse(
            request,
            "categories/partials/form.html",
            {
                "category": original,
                "icons": svc.list_icons(db),
                "error": f'Name "{name}" ist bereits vergeben.',
            },
        )
    if category is None:
        return HTMLResponse(status_code=404)
    return templates.TemplateResponse(
        request, "categories/partials/row_oob.html", {"category": category, "is_update": True}
    )


@router.delete("/{category_id}", response_class=HTMLResponse)
def categories_delete(
    request: Request, category_id: int, db: DbDep
) -> HTMLResponse:
    """Delete a category. Returns empty content (HTMX removes the row)."""
    svc.delete_category(db, category_id)
    return HTMLResponse(content="")


# ---------------------------------------------------------------------------
# Icon-set management
# ---------------------------------------------------------------------------


@router.post("/icons", response_class=HTMLResponse)
def icons_create(
    request: Request,
    db: DbDep,
    icon_name: Annotated[str, Form()],
    icon_label: Annotated[str, Form()],
) -> HTMLResponse:
    """Add an icon to the available set and return the updated icon list."""
    try:
        svc.create_icon(db, icon_name, icon_label)
    except sqlite3.IntegrityError:
        pass  # silently ignore duplicate; the list refresh will show current state
    return templates.TemplateResponse(
        request, "categories/partials/icon_list.html", {"icons": svc.list_icons(db)}
    )


@router.delete("/icons/{icon_id}", response_class=HTMLResponse)
def icons_delete(
    request: Request, icon_id: int, db: DbDep
) -> HTMLResponse:
    """Remove an icon from the available set. Returns empty content."""
    svc.delete_icon(db, icon_id)
    return HTMLResponse(content="")
