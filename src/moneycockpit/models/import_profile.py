from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ImportProfile:
    """Represents a saved CSV column-mapping profile."""

    id: int
    name: str
    date_column: str
    date_format: str
    amount_column: str
    amount_decimal_separator: str
    type_column: str | None
    type_income_value: str | None
    description_column: str | None
    category_column: str | None
    csv_delimiter: str
    csv_encoding: str
    created_at: str
