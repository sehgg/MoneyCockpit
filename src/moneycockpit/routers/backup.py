"""Backup and restore router."""

from __future__ import annotations

import sqlite3
import subprocess
from typing import Annotated

from fastapi import APIRouter, Depends, Form
from fastapi.requests import Request
from fastapi.responses import HTMLResponse

from moneycockpit.database import get_db
from moneycockpit.services import backup as svc
from moneycockpit.templating import templates

router = APIRouter(prefix="/backup", tags=["backup"])

DbDep = Annotated[sqlite3.Connection, Depends(get_db)]


def _render(
    request: Request,
    *,
    error: str | None = None,
    success: str | None = None,
) -> HTMLResponse:
    """Render the backup page with current settings and backup list."""
    folder = svc.get_backup_folder()
    return templates.TemplateResponse(
        request,
        "backup/index.html",
        {
            "backup_folder": folder,
            "backups": svc.list_backups(folder) if folder else [],
            "error": error,
            "success": success,
        },
    )


@router.get("", response_class=HTMLResponse)
def backup_page(request: Request) -> HTMLResponse:
    """Render the backup & restore page."""
    return _render(request)


@router.post("/settings", response_class=HTMLResponse)
def save_settings(
    request: Request,
    backup_folder: Annotated[str, Form()],
) -> HTMLResponse:
    """Save the backup folder setting and re-render the page."""
    svc.save_backup_folder(backup_folder.strip())
    return _render(request, success="Einstellungen gespeichert.")


@router.post("/create", response_class=HTMLResponse)
def create_backup(request: Request, db: DbDep) -> HTMLResponse:
    """Create a new backup ZIP and re-render the page."""
    try:
        zip_path = svc.create_backup(db)
        return _render(request, success=f"Backup erstellt: {zip_path.name}")
    except (ValueError, OSError) as exc:
        return _render(request, error=str(exc))


@router.get("/pick-folder", response_class=HTMLResponse)
def pick_folder(request: Request) -> HTMLResponse:
    """Open a native macOS folder picker and return the updated input element.

    Runs osascript to show the system folder chooser dialog.  On cancel the
    input is returned with the previously saved value unchanged.
    """
    result = subprocess.run(
        ["osascript", "-e", 'POSIX path of (choose folder with prompt "Backup-Ordner auswählen:")'],
        capture_output=True,
        text=True,
        timeout=120,
    )
    if result.returncode == 0:
        folder = result.stdout.strip().rstrip("/")
    else:
        folder = svc.get_backup_folder()
    return templates.TemplateResponse(
        request, "backup/partials/folder_input.html", {"backup_folder": folder}
    )


@router.post("/restore/{filename}", response_class=HTMLResponse)
def restore_backup(request: Request, filename: str) -> HTMLResponse:
    """Restore the database from a backup ZIP and re-render the page."""
    try:
        svc.restore_backup(filename)
        return _render(request, success=f"Wiederhergestellt aus: {filename}")
    except (ValueError, FileNotFoundError, OSError) as exc:
        return _render(request, error=str(exc))
