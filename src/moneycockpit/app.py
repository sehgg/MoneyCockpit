"""FastAPI application factory."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from moneycockpit.routers import (
    accounts,
    backup,
    budgets,
    categories,
    csv_import,
    dashboard,
    recurring_transactions,
    transactions,
)

_BASE_DIR = Path(__file__).parent

app = FastAPI(title="MoneyCockpit", docs_url=None, redoc_url=None)

app.mount("/static", StaticFiles(directory=str(_BASE_DIR / "static")), name="static")

app.include_router(dashboard.router)
app.include_router(accounts.router)
app.include_router(categories.router)
app.include_router(budgets.router)
app.include_router(recurring_transactions.router)
app.include_router(transactions.router)
app.include_router(csv_import.router)
app.include_router(backup.router)


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    """Redirect the root URL to the dashboard."""
    return RedirectResponse(url="/dashboard")


@app.get("/health")
def health() -> dict[str, str]:
    """Return a simple liveness check."""
    return {"status": "ok"}
