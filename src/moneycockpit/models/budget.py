"""Budget and BudgetProgress data models."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Budget:
    """A named budget grouping one or more categories with a monthly spending limit."""

    id: int
    name: str
    monthly_limit: float
    created_at: str
    category_ids: list[int] = field(default_factory=list)
    category_names: list[str] = field(default_factory=list)


@dataclass
class BudgetProgress:
    """A budget with its current spending progress for a given dashboard period."""

    id: int
    name: str
    scaled_limit: float     # monthly_limit scaled to the current period
    spent: float            # actual expenses in the period
    percentage: float       # spent / scaled_limit * 100
    bar_pct: float          # min(percentage, 100) for progress bar width
    over_budget: bool
    over_amount: float      # amount over budget (0 if not over)
    category_names: list[str]
