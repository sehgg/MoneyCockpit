"""CSV import logic: parsing, column mapping, duplicate detection, and profile CRUD."""

from __future__ import annotations

import csv
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from moneycockpit.models.import_profile import ImportProfile


@dataclass
class ColumnMapping:
    """Defines how CSV columns map to transaction fields.

    Attributes:
        date_column: CSV header for the date field.
        date_format: strptime format string, e.g. ``"%d.%m.%Y"``.
        amount_column: CSV header for the amount field.
        amount_decimal_separator: Decimal separator used in the CSV, ``,`` or ``.``.
        type_column: CSV header for the income/expense indicator. ``None`` means
            derive type from the sign of the amount.
        type_income_value: Value in ``type_column`` that means income, e.g.
            ``"Gutschrift"``. Required when ``type_column`` is set.
        description_column: Optional CSV header for the description field.
        category_column: Optional CSV header for the category name.
    """

    date_column: str
    date_format: str
    amount_column: str
    amount_decimal_separator: str = ","
    type_column: str | None = None
    type_income_value: str | None = None
    description_column: str | None = None
    category_column: str | None = None


@dataclass
class MappedRow:
    """A single CSV row after column mapping has been applied.

    Attributes:
        date: ISO 8601 date string, e.g. ``"2026-03-15"``.
        amount: Positive monetary value.
        type_: ``"income"`` or ``"expense"``.
        description: Optional transaction description.
        category_name: Optional category name from the CSV.
        is_duplicate: ``True`` if this row matches an existing transaction.
    """

    date: str
    amount: float
    type_: str
    description: str | None
    category_name: str | None
    is_duplicate: bool = False
    category_id_override: int | None = None
    category_override_applied: bool = False
    to_account_id: int | None = None
    recurring_id: int | None = None


@dataclass
class ImportResult:
    """Summary of a completed import operation.

    Attributes:
        imported: Number of rows successfully inserted.
        skipped: Number of rows skipped (duplicates or manually excluded).
    """

    imported: int
    skipped: int


def parse_csv(
    file_path: Path,
    *,
    delimiter: str = ";",
    encoding: str = "utf-8",
) -> tuple[list[str], list[dict[str, str]]]:
    """Read a CSV file and return its headers and rows.

    Args:
        file_path: Path to the CSV file on disk.
        delimiter: Field delimiter character.
        encoding: File encoding.

    Returns:
        A tuple of (headers, rows) where rows is a list of dicts keyed by
        header name.
    """
    with file_path.open(encoding=encoding, newline="") as fh:
        reader = csv.DictReader(fh, delimiter=delimiter)
        headers = list(reader.fieldnames or [])
        rows = [dict(row) for row in reader]
    return headers, rows


def map_rows(
    raw_rows: list[dict[str, str]],
    mapping: ColumnMapping,
) -> list[MappedRow]:
    """Apply a column mapping to raw CSV rows.

    Dates are converted to ISO 8601 format. Amounts are always stored as
    positive values; the sign (when no ``type_column`` is configured) determines
    whether the row is income or expense. Empty description strings are stored as
    ``None``.

    Args:
        raw_rows: List of dicts as returned by :func:`parse_csv`.
        mapping: Column mapping configuration.

    Returns:
        List of :class:`MappedRow` instances.
    """
    result: list[MappedRow] = []
    for raw in raw_rows:
        # Parse date
        raw_date = raw[mapping.date_column].strip()
        date = datetime.strptime(raw_date, mapping.date_format).strftime("%Y-%m-%d")

        # Parse amount (handle decimal separator)
        raw_amount = raw[mapping.amount_column].strip()
        if mapping.amount_decimal_separator == ",":
            raw_amount = raw_amount.replace(".", "").replace(",", ".")
        numeric_amount = float(raw_amount)

        # Determine type
        if mapping.type_column:
            raw_type = raw.get(mapping.type_column, "").strip()
            type_ = "income" if raw_type == mapping.type_income_value else "expense"
            amount = abs(numeric_amount)
        else:
            type_ = "income" if numeric_amount >= 0 else "expense"
            amount = abs(numeric_amount)

        # Optional fields
        description: str | None = None
        if mapping.description_column:
            raw_desc = raw.get(mapping.description_column, "").strip()
            description = raw_desc if raw_desc else None

        category_name: str | None = None
        if mapping.category_column:
            raw_cat = raw.get(mapping.category_column, "").strip()
            category_name = raw_cat if raw_cat else None

        result.append(
            MappedRow(
                date=date,
                amount=amount,
                type_=type_,
                description=description,
                category_name=category_name,
            )
        )
    return result


def detect_duplicates(
    conn: sqlite3.Connection,
    account_id: int,
    rows: list[MappedRow],
) -> list[MappedRow]:
    """Mark rows that already exist in the database as duplicates.

    A row is a duplicate when an existing transaction on the same account
    matches on ``date`` and ``amount``. The description is intentionally
    ignored so that manually edited descriptions do not prevent detection.

    Args:
        conn: An open database connection.
        account_id: The target account's primary key.
        rows: Mapped rows to check.

    Returns:
        The same list with :attr:`MappedRow.is_duplicate` set where applicable.
    """
    for row in rows:
        existing = conn.execute(
            """
            SELECT 1 FROM transactions
            WHERE account_id = ?
              AND date = ?
              AND amount = ?
            LIMIT 1
            """,
            (account_id, row.date, row.amount),
        ).fetchone()
        row.is_duplicate = existing is not None
    return rows


def execute_import(
    conn: sqlite3.Connection,
    account_id: int,
    rows: list[MappedRow],
) -> ImportResult:
    """Insert non-duplicate rows as transactions.

    Rows with :attr:`MappedRow.is_duplicate` set to ``True`` are skipped.
    Category names are matched case-insensitively against existing categories;
    unmatched names are ignored (``category_id`` set to ``NULL``).

    Args:
        conn: An open database connection.
        account_id: Foreign key for the target account.
        rows: Mapped rows (potentially with duplicate flags set).

    Returns:
        :class:`ImportResult` with counts of imported and skipped rows.
    """
    imported = 0
    skipped = 0

    for row in rows:
        if row.is_duplicate:
            skipped += 1
            continue

        if row.type_ == "transfer":
            category_id: int | None = None
        elif row.category_override_applied:
            category_id = row.category_id_override
        else:
            category_id = None
            if row.category_name:
                cat_row = conn.execute(
                    "SELECT id FROM categories WHERE LOWER(name) = LOWER(?)",
                    (row.category_name,),
                ).fetchone()
                if cat_row:
                    category_id = cat_row["id"]

        conn.execute(
            """INSERT INTO transactions
               (account_id, to_account_id, category_id, type, amount, date, description,
                recurring_id)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                account_id,
                row.to_account_id if row.type_ == "transfer" else None,
                category_id,
                row.type_,
                row.amount,
                row.date,
                row.description or None,
                row.recurring_id,
            ),
        )
        imported += 1

    return ImportResult(imported=imported, skipped=skipped)


# ---------------------------------------------------------------------------
# Import Profile CRUD
# ---------------------------------------------------------------------------

_SELECT_PROFILE = """
    SELECT id, name, date_column, date_format, amount_column,
           amount_decimal_separator, type_column, type_income_value,
           description_column, category_column, csv_delimiter, csv_encoding,
           created_at
    FROM import_profiles
"""


def _to_profile(row: sqlite3.Row) -> ImportProfile:
    return ImportProfile(
        id=row["id"],
        name=row["name"],
        date_column=row["date_column"],
        date_format=row["date_format"],
        amount_column=row["amount_column"],
        amount_decimal_separator=row["amount_decimal_separator"],
        type_column=row["type_column"],
        type_income_value=row["type_income_value"],
        description_column=row["description_column"],
        category_column=row["category_column"],
        csv_delimiter=row["csv_delimiter"],
        csv_encoding=row["csv_encoding"],
        created_at=row["created_at"],
    )


def list_profiles(conn: sqlite3.Connection) -> list[ImportProfile]:
    """Return all import profiles ordered by name.

    Args:
        conn: An open database connection.

    Returns:
        List of :class:`ImportProfile` dataclasses.
    """
    rows = conn.execute(_SELECT_PROFILE + " ORDER BY name").fetchall()
    return [_to_profile(r) for r in rows]


def get_profile(
    conn: sqlite3.Connection, profile_id: int
) -> ImportProfile | None:
    """Return a single import profile by primary key, or ``None``.

    Args:
        conn: An open database connection.
        profile_id: The profile's primary key.

    Returns:
        :class:`ImportProfile` or ``None`` if not found.
    """
    row = conn.execute(
        _SELECT_PROFILE + " WHERE id = ?", (profile_id,)
    ).fetchone()
    return _to_profile(row) if row else None


def create_profile(
    conn: sqlite3.Connection,
    *,
    name: str,
    date_column: str,
    date_format: str,
    amount_column: str,
    amount_decimal_separator: str = ",",
    type_column: str | None = None,
    type_income_value: str | None = None,
    description_column: str | None = None,
    category_column: str | None = None,
    csv_delimiter: str = ";",
    csv_encoding: str = "utf-8",
) -> ImportProfile:
    """Insert a new import profile and return it.

    Args:
        conn: An open database connection.
        name: User-facing display name.
        date_column: CSV column header for dates.
        date_format: strptime format string.
        amount_column: CSV column header for amounts.
        amount_decimal_separator: Decimal separator character.
        type_column: Optional CSV column for income/expense indicator.
        type_income_value: Value in ``type_column`` that means income.
        description_column: Optional CSV column for description.
        category_column: Optional CSV column for category name.
        csv_delimiter: CSV field delimiter.
        csv_encoding: CSV file encoding.

    Returns:
        The newly created :class:`ImportProfile`.
    """
    cursor = conn.execute(
        """INSERT INTO import_profiles
           (name, date_column, date_format, amount_column, amount_decimal_separator,
            type_column, type_income_value, description_column, category_column,
            csv_delimiter, csv_encoding)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            name,
            date_column,
            date_format,
            amount_column,
            amount_decimal_separator,
            type_column,
            type_income_value,
            description_column,
            category_column,
            csv_delimiter,
            csv_encoding,
        ),
    )
    profile = get_profile(conn, cursor.lastrowid)
    assert profile is not None
    return profile


def delete_profile(conn: sqlite3.Connection, profile_id: int) -> None:
    """Delete an import profile.

    Args:
        conn: An open database connection.
        profile_id: The profile's primary key.
    """
    conn.execute("DELETE FROM import_profiles WHERE id = ?", (profile_id,))
