"""Backup and restore operations for MoneyCockpit."""

from __future__ import annotations

import csv
import io
import json
import sqlite3
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path

from moneycockpit.config import APP_DIR, DB_PATH

SETTINGS_PATH: Path = APP_DIR / "settings.json"

_EXPORT_TABLES = ["icons", "accounts", "categories", "transactions", "import_profiles"]


def get_backup_folder() -> str:
    """Return the configured backup folder path, or empty string if not set."""
    if not SETTINGS_PATH.exists():
        return ""
    try:
        data = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
        return data.get("backup_folder", "")
    except (json.JSONDecodeError, OSError):
        return ""


def save_backup_folder(folder: str) -> None:
    """Persist the backup folder path in settings.json.

    Args:
        folder: Absolute path to the backup target directory.
    """
    data: dict[str, str] = {}
    if SETTINGS_PATH.exists():
        try:
            data = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            pass
    data["backup_folder"] = folder
    SETTINGS_PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def create_backup(conn: sqlite3.Connection) -> Path:
    """Create a ZIP backup containing the raw database and CSV exports of all tables.

    Uses the SQLite backup API to produce a consistent DB snapshot, then writes
    it alongside per-table CSV exports into a timestamped ZIP in the configured folder.

    Args:
        conn: An open database connection (used for CSV exports and DB snapshot).

    Returns:
        Path to the created ZIP file.

    Raises:
        ValueError: If no backup folder is configured.
        OSError: If the backup directory cannot be created or the ZIP cannot be written.
    """
    folder = get_backup_folder()
    if not folder:
        raise ValueError("Kein Backup-Ordner konfiguriert.")

    backup_dir = Path(folder)
    backup_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    zip_path = backup_dir / f"moneycockpit_backup_{timestamp}.zip"

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        # Create a consistent DB snapshot via the SQLite backup API
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp_file:
            tmp_db_path = Path(tmp_file.name)
        try:
            snap_conn = sqlite3.connect(str(tmp_db_path))
            try:
                conn.backup(snap_conn)
            finally:
                snap_conn.close()
            zf.write(tmp_db_path, "MoneyCockpit.db")
        finally:
            tmp_db_path.unlink(missing_ok=True)

        for table in _EXPORT_TABLES:
            zf.writestr(f"{table}.csv", _table_to_csv(conn, table))

    return zip_path


def _table_to_csv(conn: sqlite3.Connection, table: str) -> str:
    """Export a single table to a CSV string.

    Args:
        conn: An open database connection.
        table: Table name to export (must be a known, trusted name from _EXPORT_TABLES).

    Returns:
        CSV content as a UTF-8 string.
    """
    cursor = conn.execute(f"SELECT * FROM {table}")  # noqa: S608
    columns = [d[0] for d in (cursor.description or [])]
    rows = cursor.fetchall()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(columns)
    writer.writerows([list(row) for row in rows])
    return output.getvalue()


def list_backups(folder: str) -> list[dict[str, str]]:
    """List ZIP backups in the given folder, sorted newest first.

    Args:
        folder: Path to the backup directory.

    Returns:
        List of dicts with keys: filename, size_mb, created_at.
    """
    backup_dir = Path(folder)
    if not backup_dir.exists():
        return []

    result: list[dict[str, str]] = []
    for f in sorted(backup_dir.glob("moneycockpit_backup_*.zip"), reverse=True):
        stat = f.stat()
        result.append(
            {
                "filename": f.name,
                "size_mb": f"{stat.st_size / (1024 * 1024):.2f}",
                "created_at": datetime.fromtimestamp(stat.st_mtime).strftime("%d.%m.%Y %H:%M:%S"),
            }
        )
    return result


def restore_backup(filename: str) -> None:
    """Replace the current database with the one from a backup ZIP.

    Opens independent SQLite connections so the caller's connection is not
    affected.  Uses the SQLite backup API for a safe, atomic restore.

    Args:
        filename: The ZIP filename (basename only, no directory).

    Raises:
        ValueError: If no backup folder is configured or the ZIP has no DB file.
        FileNotFoundError: If the ZIP file does not exist.
        OSError: On file system errors during extraction or copy.
    """
    folder = get_backup_folder()
    if not folder:
        raise ValueError("Kein Backup-Ordner konfiguriert.")

    zip_path = Path(folder) / filename
    if not zip_path.exists():
        raise FileNotFoundError(f"Backup nicht gefunden: {filename}")

    with zipfile.ZipFile(zip_path, "r") as zf:
        if "MoneyCockpit.db" not in zf.namelist():
            raise ValueError("Backup enthält keine Datenbankdatei (MoneyCockpit.db).")

        with tempfile.TemporaryDirectory() as tmp_dir:
            zf.extract("MoneyCockpit.db", tmp_dir)
            backup_db_path = Path(tmp_dir) / "MoneyCockpit.db"

            source = sqlite3.connect(str(backup_db_path))
            dest = sqlite3.connect(str(DB_PATH))
            try:
                source.backup(dest)
            finally:
                source.close()
                dest.close()
