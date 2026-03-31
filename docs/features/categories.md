# Feature: Categories

## Overview

Categories classify transactions (e.g. "Lebensmittel", "Miete", "Gehalt"). Each category has a name, a Lucide icon, and a hex colour. The colour and icon are used throughout the UI for visual identification — in transaction rows, the dashboard expense charts, and the category list itself.

## Default Data

Nine categories are seeded automatically on first launch:

| Name | Icon | Colour |
|---|---|---|
| Bildung | graduation-cap | #00BCD4 |
| Freizeit | gamepad-2 | #9C27B0 |
| Gehalt | circle-dollar-sign | #43A047 |
| Gesundheit | heart-pulse | #F44336 |
| Lebensmittel | shopping-cart | #4CAF50 |
| Restaurant | utensils | #E91E63 |
| Sonstiges | package | #9E9E9E |
| Transport | car | #FF9800 |
| Wohnen | home | #2196F3 |

## Functionality

### Create
- The user clicks "Neue Kategorie" to load the form panel.
- The form includes a name field, a colour picker (`<input type="color">`), and an icon picker (see below).
- Category names must be unique.

### Read
- The categories page lists all categories sorted alphabetically.
- Each row shows: name, icon chip (icon + name, coloured), colour swatch + hex code.

### Update
- Clicking the edit icon loads the same form panel pre-filled with the current values.
- On save, the row is updated in place via OOB swap.

### Delete
- A browser confirmation dialog is shown before deletion.
- **Deleting a category does not delete linked transactions.** Transactions keep their row but their `category_id` is set to `NULL` (`ON DELETE SET NULL`). See [ADR-006](../decisions/006-category-deletion.md).

## Icon Picker

The icon picker is a CSS-only radio grid rendered server-side. Each available icon is a `<label>` wrapping a visually hidden `<input type="radio">`. The selected state is indicated with Tailwind's `has-[:checked]` variant — no JavaScript required.

Icons available in the picker come from the **icons table** in the database, not from a hardcoded list. This means the user can customise the available set.

## Icon Set Management

A separate "Verfügbare Icons" section at the bottom of the categories page lets the user:

- **Add** an icon by entering its Lucide icon name (e.g. `wallet`) and a German display label.
- **Remove** any icon from the set by clicking the × button on its chip.

Adding a duplicate icon name is silently ignored. Removing an icon from the set does not affect categories that already use it — it only removes the icon from future selections.

The set is stored in the `icons` table and seeded with 30 Lucide icons on first launch.

## UI Behaviour (HTMX)

| Action | HTMX pattern |
|---|---|
| Open create form | `hx-get /categories/new` → `#form-slot innerHTML` |
| Create category | `hx-post /categories` → new `<tr>` prepended; OOB clears form slot |
| Open edit form | `hx-get /categories/{id}/edit` → `#form-slot innerHTML` |
| Save edit | `hx-put /categories/{id}` → OOB `outerHTML` replaces row; main content clears form slot |
| Delete | `hx-delete /categories/{id}` → row removed |
| Add icon | `hx-post /categories/icons` → `#icon-list innerHTML` replaced |
| Remove icon | `hx-delete /categories/icons/{id}` → icon chip removed (`outerHTML` → empty) |

## Related Files

| Type | Path |
|---|---|
| Model | `src/moneycockpit/models/category.py` |
| Service | `src/moneycockpit/services/categories.py` |
| Router | `src/moneycockpit/routers/categories.py` |
| Templates | `src/moneycockpit/templates/categories/` |
| Tests | `tests/test_categories.py` |
