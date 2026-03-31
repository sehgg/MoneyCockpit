# ADR-004: Icon System — User-Editable Lucide Set Stored in the Database

**Status:** Accepted  
**Date:** 2026-03-31

## Context

Categories need an icon for visual identification. The requirements discussed were:

- Icons should come from a **fixed set** to ensure visual consistency (no arbitrary image uploads).
- The set should be **user-editable** — the user can add icons they want and remove ones they never use.

The options considered were:

1. **Hardcoded list** — a fixed set defined in source code, not editable without a code change.
2. **Free emoji input** — the user types any Unicode emoji; no consistency guarantees.
3. **Fixed set stored in DB, user-editable** — seeded defaults, but the user can extend or trim the set via the UI.

## Decision

Use **Lucide Icons** as the icon library. The available set is stored in the **`icons` table** in the database, seeded with 30 icons on first launch. The user can add new icons (by Lucide icon name + German label) and delete existing ones from the "Verfügbare Icons" section on the categories page.

## Rationale

**Lucide** was chosen because it is a consistent, well-maintained SVG icon set, available from CDN with a single `<script>` tag. Icons are rendered by calling `lucide.createIcons()` after each DOM update.

Storing the set **in the database** (rather than in a config file or source code) was chosen because it makes the UI-driven add/remove flow natural: the same SQLite connection and HTMX patterns used for other CRUD operations apply directly.

**Emoji input** was rejected because emoji vary significantly across macOS versions and are not as visually consistent as a dedicated icon set.

The **icon picker** in the category form is a CSS-only radio button grid — no JavaScript is needed to select an icon. Tailwind's `has-[:checked]` variant highlights the selected icon.

## Default Icon Set (30 icons)

`baby`, `book`, `briefcase`, `car`, `circle-dollar-sign`, `coffee`, `dumbbell`, `fuel`, `gamepad-2`, `gift`, `graduation-cap`, `heart-pulse`, `home`, `music`, `package`, `paw-print`, `piggy-bank`, `plane`, `scissors`, `shield`, `shirt`, `shopping-cart`, `stethoscope`, `train`, `trending-up`, `tv`, `utensils`, `wifi`, `wrench`, `zap`

## Consequences

- Adding a new icon requires knowing the exact Lucide icon name. Users can look these up at [lucide.dev](https://lucide.dev).
- Removing an icon from the available set does not affect categories that already use it — the icon continues to render correctly because Lucide is always loaded in full.
- If Lucide ever renames an icon, existing category icons would silently stop rendering. This is an acceptable risk for a local personal app.
