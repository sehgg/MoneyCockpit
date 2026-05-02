# Feature: Backup & Restore

## Overview

A manual backup writes a timestamped ZIP file containing both a consistent SQLite snapshot of the database and CSV exports of every domain table. Restore replaces the live database with the snapshot from a chosen backup file. Both operations are local-only — there is no cloud upload.

## Storage

- Backups go to a user-configured target directory (e.g. `~/Documents/MoneyCockpit Backups/`). The directory is chosen via a native macOS folder picker.
- The directory path is persisted in `~/.moneycockpit/settings.json` under the key `backup_folder`.
- Backup file name pattern: `moneycockpit_backup_YYYY-MM-DD_HH-MM-SS.zip`.

The settings file is created on first save and is the only stateful sibling of the database under `~/.moneycockpit/`.

## Backup Contents

Each ZIP contains:

| Entry                  | Source                                                                          |
|------------------------|---------------------------------------------------------------------------------|
| `MoneyCockpit.db`      | A consistent SQLite snapshot produced via the [SQLite Online Backup API](https://www.sqlite.org/backup.html) (`conn.backup(snapshot_conn)`). |
| `icons.csv`            | `SELECT * FROM icons`                                                           |
| `accounts.csv`         | `SELECT * FROM accounts`                                                        |
| `categories.csv`       | `SELECT * FROM categories`                                                      |
| `transactions.csv`     | `SELECT * FROM transactions`                                                    |
| `import_profiles.csv`  | `SELECT * FROM import_profiles`                                                 |

The raw `.db` is the authoritative source for restore. The CSVs are for human inspection and ad-hoc external processing — they're a convenience, not part of the restore path.

## Restore

The user picks a ZIP file from the listed backups. The router:

1. Extracts only `MoneyCockpit.db` into a temporary directory.
2. Opens it via a fresh `sqlite3` connection.
3. Calls `source.backup(dest)` with `dest` pointing at the live `~/.moneycockpit/MoneyCockpit.db`.
4. Closes both connections.

The Online Backup API performs a page-by-page copy with proper locking, so the live DB is replaced atomically. The user's open browser tab(s) keep working — subsequent requests get the new data because each request opens a fresh connection.

## Failure Modes

| Situation                                | Behaviour                                                              |
|------------------------------------------|------------------------------------------------------------------------|
| No backup folder configured              | Backup/restore button shows "Kein Backup-Ordner konfiguriert"          |
| Configured folder doesn't exist          | Backup creates it (`mkdir -p`); restore raises `FileNotFoundError`     |
| ZIP missing `MoneyCockpit.db`            | Restore raises `ValueError("Backup enthält keine Datenbankdatei …")`   |
| Backup folder unwritable / restore I/O   | Caught and surfaced inline as a red error banner above the page        |

## UI Behaviour

The backup page is a simple full-render form, **not** HTMX-driven:

| Route                                | Method | Purpose                                              |
|--------------------------------------|--------|------------------------------------------------------|
| `GET /backup`                        | GET    | Render the page (folder input, list of backups)      |
| `POST /backup/settings`              | POST   | Save the backup folder setting                       |
| `POST /backup/create`                | POST   | Create a new backup ZIP                              |
| `GET /backup/pick-folder`            | GET    | Open the macOS native folder picker (osascript)      |
| `POST /backup/restore/{filename}`    | POST   | Restore from the named ZIP file                      |

The folder picker invocation runs `osascript -e 'POSIX path of (choose folder with prompt …)'` — a 2-second native dialog. The chosen path is returned as a small HTMX partial that updates only the input field; the rest of the page stays put.

## Privacy

The CSV exports inside the ZIP contain raw transaction data. Treat backup files like the database itself — they are unencrypted and should not be stored in unprotected cloud locations without external encryption (e.g. encrypted disk image).

## Related Files

| Type      | Path                                                |
|-----------|-----------------------------------------------------|
| Service   | `src/moneycockpit/services/backup.py`               |
| Router    | `src/moneycockpit/routers/backup.py`                |
| Templates | `src/moneycockpit/templates/backup/`                |
| Settings  | `~/.moneycockpit/settings.json` (created at runtime)|
