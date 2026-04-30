"""RecurringTransaction data model."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class RecurringTransaction:
    """A template that describes a repeating income, expense, or transfer."""

    id: int
    name: str
    type: str               # income / expense / transfer
    amount: float
    account_id: int
    account_name: str
    to_account_id: int | None
    to_account_name: str | None
    category_id: int | None
    category_name: str | None
    recurrence: str         # monthly / quarterly / yearly
    next_date: str          # ISO date – user-defined base date for occurrence calculation
    start_date: str
    end_date: str | None
    created_at: str
    next_occurrence: str | None  # computed: next occurrence date after today
