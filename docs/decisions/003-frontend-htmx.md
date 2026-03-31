# ADR-003: Frontend — HTMX with Server-Side Rendering

**Status:** Accepted  
**Date:** 2026-03-31

## Context

The UI requirement was "a modern HTML-based UI" running locally. The two realistic approaches were:

1. **Single-Page Application (SPA)** — a JavaScript framework (React, Vue, Svelte) consuming a JSON API.
2. **Server-Side Rendering (SSR) + HTMX** — Jinja2 templates rendered by FastAPI, enhanced with HTMX for partial updates.

## Decision

Use **HTMX** for frontend interactivity with **Jinja2** for server-side HTML rendering.

## Rationale

An **SPA** was rejected for the following reasons:

- It would require a Node.js toolchain (npm, a bundler) for a project that otherwise has no JavaScript build step.
- It splits the application into two separate codebases (Python API + JS frontend) with a JSON contract between them.
- State management in a client-side framework adds complexity that is unnecessary for a single-user app.

**HTMX** was chosen because:

- All dynamic behaviour (table row inserts, inline edits, form submissions, partial refreshes) can be expressed as HTML attributes without writing custom JavaScript.
- The server remains the single source of truth — no client-side state synchronisation required.
- The entire interaction model is visible in the HTML templates — no hidden event bus or store to understand.
- HTMX's **out-of-band (OOB) swap** feature allows a single HTTP response to update multiple parts of the page simultaneously (e.g. inserting a new table row and clearing the form panel).

## HTMX Patterns Used

| Pattern | Used for |
|---|---|
| `hx-get` / `hx-target` + `innerHTML` | Load forms into the `#form-slot` panel |
| `hx-post` / `hx-target` + `afterbegin` | Prepend new rows to table bodies |
| `hx-put` / `hx-target` + `outerHTML` | Replace inline edit rows with display rows |
| `hx-delete` / `hx-swap="outerHTML"` | Remove deleted rows (server returns empty string) |
| `hx-swap-oob` | Clear form slot after successful create/update |

## Consequences

- HTMX requires a CDN request on first load. An offline alternative would bundle HTMX as a static file.
- Charts (Chart.js) still require some custom JavaScript for initialisation; HTMX does not handle canvas-based components.
- Each page's HTML is rendered entirely on the server — response times are bounded by SQLite query speed, which is negligible for this data volume.
