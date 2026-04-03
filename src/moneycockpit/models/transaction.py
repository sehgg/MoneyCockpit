from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Transaction:
    """Represents a transaction row joined with account and category data."""

    id: int
    account_id: int
    account_name: str
    to_account_id: int | None    # only set for transfers
    to_account_name: str | None  # only set for transfers
    category_id: int | None
    category_name: str | None
    category_icon: str | None
    category_color: str | None
    type: str           # "income" | "expense" | "transfer"
    amount: float
    date: str           # ISO 8601: "YYYY-MM-DD"
    description: str | None
    created_at: str
