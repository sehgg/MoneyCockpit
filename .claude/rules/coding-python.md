# Python Coding Conventions

> Rule file for Claude Code – load when working on any Python code.

## Type Hints

- **Every function** gets type hints on all parameters and the return type – no exceptions.
- Use `from __future__ import annotations` at the top of files where needed.
- Prefer specific types over `Any`; use `Any` only when genuinely unavoidable.

```python
# correct
def get_monthly_summary(year: int, month: int) -> MonthlySummary:
    ...

# wrong
def get_monthly_summary(year, month):
    ...
```

## Docstrings

- **Every public function and class** gets a docstring – Google style.
- Private helpers (`_name`) only need a docstring when the logic is non-obvious.

```python
def get_monthly_summary(year: int, month: int) -> MonthlySummary:
    """Calculate the financial summary for a given month.

    Args:
        year: The calendar year (e.g. 2025).
        month: The month number (1-12).

    Returns:
        A MonthlySummary with income, expenses, and balance.

    Raises:
        ValueError: If month is not in range 1-12.
    """
```

## Imports

- **No star imports** – always explicit.
- Group imports: stdlib → third-party → local, separated by blank lines.
- Use full package paths for local imports.

```python
# correct
from backend.models.account import Account
from backend.schemas.transaction import TransactionCreate

# wrong
from backend.models import *
```