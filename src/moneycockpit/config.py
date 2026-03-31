from __future__ import annotations

from pathlib import Path

APP_DIR: Path = Path.home() / ".moneycockpit"
DB_PATH: Path = APP_DIR / "MoneyCockpit.db"

HOST: str = "127.0.0.1"
PORT: int = 8765
