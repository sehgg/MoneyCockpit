# ADR-001: Tech Stack

**Status:** Accepted  
**Date:** 2026-03-31

## Context

MoneyCockpit is a local-first macOS desktop app with an HTML-based UI. It runs entirely on the user's machine with no cloud backend. The stack had to satisfy:

- No build pipeline (no Node.js, no bundler, no transpilation step).
- Pure Python backend — the language the project already mandated.
- A real browser-based UI that looks modern without requiring a full SPA framework.
- No external services or accounts.

## Decision

| Layer | Choice |
|---|---|
| Backend framework | **FastAPI** |
| HTML rendering | **Jinja2** (server-side) |
| Frontend interactivity | **HTMX** (via CDN) |
| Styling | **Tailwind CSS** (via CDN Play) |
| Charts | **Chart.js 4** (via CDN) |
| Icons | **Lucide** (via CDN) |
| Launcher | `python -m moneycockpit` → `uvicorn` + `webbrowser.open` |

## Rationale

**FastAPI** was chosen over Flask or Django because it ships with Pydantic for input validation, has clean dependency injection, and is well-suited to a lightweight single-user app.

**Jinja2** (server-side rendering) was chosen over a JavaScript framework because it eliminates all client-side state management complexity and works naturally with HTMX.

**HTMX** replaces the need for a SPA framework. Dynamic UI updates (form submissions, row inserts, row deletions) are handled by returning HTML fragments from the server, which HTMX swaps into the page. This keeps the frontend simple and the entire app in one language (Python + HTML).

**Tailwind CSS via CDN** avoids any build step. The Play CDN is acceptable for a local dev app where network access is available; for a fully offline build a pre-generated CSS file could replace it later.

**Chart.js** was chosen for the dashboard charts because it is mature, well-documented, and requires no build step when loaded from CDN.

## Consequences

- No Node.js or npm required to run or develop the app.
- All dynamic behaviour is expressible as HTMX attributes in HTML — no custom JavaScript beyond chart initialisation.
- The app requires an internet connection on first load to fetch CDN assets. An offline build is a future option.
