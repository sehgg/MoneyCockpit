"""CSV import wizard router."""

from __future__ import annotations

import json
import sqlite3
import tempfile
import uuid
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.requests import Request
from fastapi.responses import HTMLResponse

from moneycockpit.database import get_db
from moneycockpit.services import accounts as accounts_svc
from moneycockpit.services import categories as categories_svc
from moneycockpit.services import csv_import as svc
from moneycockpit.services import recurring_transactions as recurring_svc
from moneycockpit.services.csv_import import ColumnMapping
from moneycockpit.templating import templates

router = APIRouter(prefix="/csv-import", tags=["csv-import"])

DbDep = Annotated[sqlite3.Connection, Depends(get_db)]

_TEMP_DIR = Path(tempfile.gettempdir()) / "moneycockpit_imports"
_TEMP_DIR.mkdir(exist_ok=True)


def _save_temp_file(data: bytes) -> str:
    """Write upload bytes to a temp file and return a unique ID referencing it."""
    temp_id = str(uuid.uuid4())
    (_TEMP_DIR / temp_id).write_bytes(data)
    return temp_id


def _temp_path(temp_id: str) -> Path:
    return _TEMP_DIR / temp_id


def _mapping_from_form(
    date_column: str,
    date_format: str,
    amount_column: str,
    amount_decimal_separator: str,
    type_column: str | None,
    type_income_value: str | None,
    description_column: str | None,
    category_column: str | None,
) -> ColumnMapping:
    return ColumnMapping(
        date_column=date_column,
        date_format=date_format,
        amount_column=amount_column,
        amount_decimal_separator=amount_decimal_separator,
        type_column=type_column or None,
        type_income_value=type_income_value or None,
        description_column=description_column or None,
        category_column=category_column or None,
    )


@router.get("", response_class=HTMLResponse)
def csv_import_page(request: Request, db: DbDep) -> HTMLResponse:
    """Render the CSV upload page with the list of saved import profiles."""
    return templates.TemplateResponse(
        request,
        "csv_import/index.html",
        {
            "accounts": accounts_svc.list_accounts(db),
            "profiles": svc.list_profiles(db),
        },
    )


@router.post("/map", response_class=HTMLResponse)
def csv_import_map(
    request: Request,
    db: DbDep,
    file: Annotated[UploadFile, File()],
    account_id: Annotated[int, Form()],
    csv_delimiter: Annotated[str, Form()] = ";",
    csv_encoding: Annotated[str, Form()] = "utf-8",
    profile_id: Annotated[int | None, Form()] = None,
) -> HTMLResponse:
    """Save the uploaded CSV to a temp file and render the column-mapping form.

    If a ``profile_id`` is supplied the mapping fields are pre-filled from that
    profile.
    """
    data = file.file.read()
    temp_id = _save_temp_file(data)

    headers, _ = svc.parse_csv(
        _temp_path(temp_id), delimiter=csv_delimiter, encoding=csv_encoding
    )

    profile = svc.get_profile(db, profile_id) if profile_id else None

    return templates.TemplateResponse(
        request,
        "csv_import/map.html",
        {
            "accounts": accounts_svc.list_accounts(db),
            "profiles": svc.list_profiles(db),
            "headers": headers,
            "temp_id": temp_id,
            "account_id": account_id,
            "csv_delimiter": csv_delimiter,
            "csv_encoding": csv_encoding,
            "profile": profile,
        },
    )


@router.post("/preview", response_class=HTMLResponse)
def csv_import_preview(
    request: Request,
    db: DbDep,
    temp_id: Annotated[str, Form()],
    account_id: Annotated[int, Form()],
    date_column: Annotated[str, Form()],
    date_format: Annotated[str, Form()],
    amount_column: Annotated[str, Form()],
    amount_decimal_separator: Annotated[str, Form()] = ",",
    type_column: Annotated[str | None, Form()] = None,
    type_income_value: Annotated[str | None, Form()] = None,
    description_column: Annotated[str | None, Form()] = None,
    category_column: Annotated[str | None, Form()] = None,
    csv_delimiter: Annotated[str, Form()] = ";",
    csv_encoding: Annotated[str, Form()] = "utf-8",
    save_profile_name: Annotated[str | None, Form()] = None,
) -> HTMLResponse:
    """Parse the temp CSV with the given mapping and return a preview table."""
    _, raw_rows = svc.parse_csv(
        _temp_path(temp_id), delimiter=csv_delimiter, encoding=csv_encoding
    )
    mapping = _mapping_from_form(
        date_column, date_format, amount_column, amount_decimal_separator,
        type_column, type_income_value, description_column, category_column,
    )
    rows = svc.map_rows(raw_rows, mapping)
    rows = svc.detect_duplicates(db, account_id, rows)

    # Auto-detect recurring transaction matches from saved description rules
    rules = recurring_svc.get_description_rules(db)
    for row in rows:
        if row.description and row.description in rules:
            row.recurring_id = rules[row.description]

    categories = categories_svc.list_categories(db)
    accounts = accounts_svc.list_accounts(db)
    recurring_transactions = recurring_svc.list_recurring_transactions(db)
    return templates.TemplateResponse(
        request,
        "csv_import/preview.html",
        {
            "rows": rows,
            "categories": categories,
            "categories_json": json.dumps([{"id": c.id, "name": c.name} for c in categories]),
            "accounts": accounts,
            "accounts_json": json.dumps([{"id": a.id, "name": a.name} for a in accounts]),
            "recurring_transactions": recurring_transactions,
            "temp_id": temp_id,
            "account_id": account_id,
            "date_column": date_column,
            "date_format": date_format,
            "amount_column": amount_column,
            "amount_decimal_separator": amount_decimal_separator,
            "type_column": type_column or "",
            "type_income_value": type_income_value or "",
            "description_column": description_column or "",
            "category_column": category_column or "",
            "csv_delimiter": csv_delimiter,
            "csv_encoding": csv_encoding,
            "save_profile_name": save_profile_name or "",
        },
    )


@router.post("/confirm", response_class=HTMLResponse)
def csv_import_confirm(
    request: Request,
    db: DbDep,
    temp_id: Annotated[str, Form()],
    account_id: Annotated[int, Form()],
    date_column: Annotated[str, Form()],
    date_format: Annotated[str, Form()],
    amount_column: Annotated[str, Form()],
    amount_decimal_separator: Annotated[str, Form()] = ",",
    type_column: Annotated[str | None, Form()] = None,
    type_income_value: Annotated[str | None, Form()] = None,
    description_column: Annotated[str | None, Form()] = None,
    category_column: Annotated[str | None, Form()] = None,
    csv_delimiter: Annotated[str, Form()] = ";",
    csv_encoding: Annotated[str, Form()] = "utf-8",
    excluded_rows: Annotated[list[int] | None, Form()] = None,
    save_profile_name: Annotated[str | None, Form()] = None,
    row_description: Annotated[list[str], Form()] = [],
    row_category_id: Annotated[list[str], Form()] = [],
    row_date: Annotated[list[str], Form()] = [],
    row_amount: Annotated[list[str], Form()] = [],
    row_type: Annotated[list[str], Form()] = [],
    extra_row_date: Annotated[list[str], Form()] = [],
    extra_row_amount: Annotated[list[str], Form()] = [],
    extra_row_type: Annotated[list[str], Form()] = [],
    extra_row_description: Annotated[list[str], Form()] = [],
    extra_row_category_id: Annotated[list[str], Form()] = [],
    row_to_account_id: Annotated[list[str], Form()] = [],
    extra_row_to_account_id: Annotated[list[str], Form()] = [],
    row_recurring_id: Annotated[list[str], Form()] = [],
) -> HTMLResponse:
    """Execute the import and render the summary page."""
    _, raw_rows = svc.parse_csv(
        _temp_path(temp_id), delimiter=csv_delimiter, encoding=csv_encoding
    )
    mapping = _mapping_from_form(
        date_column, date_format, amount_column, amount_decimal_separator,
        type_column, type_income_value, description_column, category_column,
    )
    rows = svc.map_rows(raw_rows, mapping)

    # Apply all per-row overrides BEFORE duplicate detection so the check
    # reflects the values that will actually be inserted.
    for idx, row in enumerate(rows):
        if idx < len(row_date) and row_date[idx].strip():
            row.date = row_date[idx].strip()
        if idx < len(row_amount) and row_amount[idx].strip():
            row.amount = abs(float(row_amount[idx].strip()))
        if idx < len(row_type) and row_type[idx].strip():
            row.type_ = row_type[idx].strip()
        if idx < len(row_description):
            row.description = row_description[idx].strip() or None
        if idx < len(row_category_id):
            raw_cat = row_category_id[idx].strip()
            row.category_id_override = int(raw_cat) if raw_cat else None
            row.category_override_applied = True
        if idx < len(row_to_account_id):
            raw_ta = row_to_account_id[idx].strip()
            row.to_account_id = int(raw_ta) if raw_ta else None
        # Apply recurring transaction: set recurring_id and pre-fill category
        if idx < len(row_recurring_id):
            raw_rid = row_recurring_id[idx].strip()
            row.recurring_id = int(raw_rid) if raw_rid else None
        if row.recurring_id and row.type_ != "transfer":
            # Apply category from recurring transaction only when no explicit override
            raw_cat = row_category_id[idx].strip() if idx < len(row_category_id) else ""
            if not raw_cat:
                rt = recurring_svc.get_recurring_transaction(db, row.recurring_id)
                if rt and rt.category_id:
                    row.category_id_override = rt.category_id
                    row.category_override_applied = True

    # Append split rows contributed by the split editor (not tied to a CSV row).
    for i, date in enumerate(extra_row_date):
        if not date.strip():
            continue
        amount_str = extra_row_amount[i].strip() if i < len(extra_row_amount) else ""
        type_str = extra_row_type[i].strip() if i < len(extra_row_type) else "expense"
        desc = extra_row_description[i].strip() if i < len(extra_row_description) else ""
        cat_str = extra_row_category_id[i].strip() if i < len(extra_row_category_id) else ""
        ta_str = extra_row_to_account_id[i].strip() if i < len(extra_row_to_account_id) else ""
        rows.append(
            svc.MappedRow(
                date=date.strip(),
                amount=abs(float(amount_str)) if amount_str else 0.01,
                type_=type_str or "expense",
                description=desc or None,
                category_name=None,
                category_id_override=int(cat_str) if cat_str else None,
                category_override_applied=True,
                to_account_id=int(ta_str) if ta_str else None,
            )
        )

    rows = svc.detect_duplicates(db, account_id, rows)

    # Apply manual exclusions from the preview step.
    # excluded_rows indices refer only to the original CSV rows (0-based).
    excluded_set = set(excluded_rows or [])
    for idx, row in enumerate(rows):
        if idx in excluded_set:
            row.is_duplicate = True

    if save_profile_name and save_profile_name.strip():
        svc.create_profile(
            db,
            name=save_profile_name.strip(),
            date_column=date_column,
            date_format=date_format,
            amount_column=amount_column,
            amount_decimal_separator=amount_decimal_separator,
            type_column=type_column or None,
            type_income_value=type_income_value or None,
            description_column=description_column or None,
            category_column=category_column or None,
            csv_delimiter=csv_delimiter,
            csv_encoding=csv_encoding,
        )

    result = svc.execute_import(db, account_id, rows)

    # Save description → recurring_id rules for matched, imported rows
    for row in rows:
        if not row.is_duplicate and row.recurring_id and row.description:
            recurring_svc.upsert_description_rule(db, row.recurring_id, row.description)

    # Clean up temp file
    try:
        _temp_path(temp_id).unlink(missing_ok=True)
    except OSError:
        pass

    return templates.TemplateResponse(
        request,
        "csv_import/confirm.html",
        {"result": result},
    )


@router.post("/profiles", response_class=HTMLResponse)
def csv_import_create_profile(
    request: Request,
    db: DbDep,
    name: Annotated[str, Form()],
    date_column: Annotated[str, Form()],
    date_format: Annotated[str, Form()],
    amount_column: Annotated[str, Form()],
    amount_decimal_separator: Annotated[str, Form()] = ",",
    type_column: Annotated[str | None, Form()] = None,
    type_income_value: Annotated[str | None, Form()] = None,
    description_column: Annotated[str | None, Form()] = None,
    category_column: Annotated[str | None, Form()] = None,
    csv_delimiter: Annotated[str, Form()] = ";",
    csv_encoding: Annotated[str, Form()] = "utf-8",
) -> HTMLResponse:
    """Create a named import profile and return the updated profile list partial."""
    svc.create_profile(
        db,
        name=name,
        date_column=date_column,
        date_format=date_format,
        amount_column=amount_column,
        amount_decimal_separator=amount_decimal_separator,
        type_column=type_column or None,
        type_income_value=type_income_value or None,
        description_column=description_column or None,
        category_column=category_column or None,
        csv_delimiter=csv_delimiter,
        csv_encoding=csv_encoding,
    )
    return templates.TemplateResponse(
        request,
        "csv_import/partials/profile_list.html",
        {"profiles": svc.list_profiles(db)},
    )


@router.delete("/profiles/{profile_id}", response_class=HTMLResponse)
def csv_import_delete_profile(
    request: Request,
    profile_id: int,
    db: DbDep,
) -> HTMLResponse:
    """Delete an import profile and return the updated profile list partial."""
    svc.delete_profile(db, profile_id)
    return templates.TemplateResponse(
        request,
        "csv_import/partials/profile_list.html",
        {"profiles": svc.list_profiles(db)},
    )
