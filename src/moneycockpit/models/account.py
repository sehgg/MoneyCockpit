from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Account:
    """Represents a row from the accounts table, enriched with a transaction count."""

    id: int
    name: str
    created_at: str
    transaction_count: int = field(default=0)
