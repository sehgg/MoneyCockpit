"""Entry point: python -m moneycockpit"""

from __future__ import annotations

import threading
import time
import webbrowser

import uvicorn

from moneycockpit.config import HOST, PORT
from moneycockpit.database import init_db
from moneycockpit.seed import seed_defaults


def _open_browser() -> None:
    """Open the browser after a short delay to let the server start."""
    time.sleep(1.2)
    webbrowser.open(f"http://{HOST}:{PORT}")


def main() -> None:
    """Initialise the database, seed defaults, then start the web server."""
    init_db()
    seed_defaults()
    threading.Thread(target=_open_browser, daemon=True).start()
    uvicorn.run("moneycockpit.app:app", host=HOST, port=PORT, reload=False)


if __name__ == "__main__":
    main()
