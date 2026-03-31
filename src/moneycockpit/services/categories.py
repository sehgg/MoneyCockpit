"""CRUD operations for the categories and icons tables."""

from __future__ import annotations

import sqlite3

from moneycockpit.models.category import Category, Icon


def _to_category(row: sqlite3.Row) -> Category:
    return Category(
        id=row["id"],
        name=row["name"],
        icon=row["icon"],
        color=row["color"],
        created_at=row["created_at"],
    )


def _to_icon(row: sqlite3.Row) -> Icon:
    return Icon(id=row["id"], name=row["name"], label=row["label"])


# ---------------------------------------------------------------------------
# Categories
# ---------------------------------------------------------------------------


def list_categories(conn: sqlite3.Connection) -> list[Category]:
    """Return all categories ordered by name.

    Args:
        conn: An open database connection.

    Returns:
        List of Category dataclasses.
    """
    rows = conn.execute(
        "SELECT id, name, icon, color, created_at FROM categories ORDER BY name COLLATE NOCASE"
    ).fetchall()
    return [_to_category(r) for r in rows]


def get_category(conn: sqlite3.Connection, category_id: int) -> Category | None:
    """Return a single category by primary key, or None if not found.

    Args:
        conn: An open database connection.
        category_id: The category's primary key.

    Returns:
        Category dataclass or None.
    """
    row = conn.execute(
        "SELECT id, name, icon, color, created_at FROM categories WHERE id = ?",
        (category_id,),
    ).fetchone()
    return _to_category(row) if row else None


def create_category(
    conn: sqlite3.Connection, name: str, icon: str, color: str
) -> Category:
    """Insert a new category and return it.

    Args:
        conn: An open database connection.
        name: Display name (must be unique).
        icon: Lucide icon name.
        color: Hex color string (e.g. "#4CAF50").

    Returns:
        The newly created Category.

    Raises:
        sqlite3.IntegrityError: If a category with the same name already exists.
    """
    cursor = conn.execute(
        "INSERT INTO categories (name, icon, color) VALUES (?, ?, ?)",
        (name.strip(), icon, color),
    )
    category = get_category(conn, cursor.lastrowid)
    assert category is not None
    return category


def update_category(
    conn: sqlite3.Connection,
    category_id: int,
    name: str,
    icon: str,
    color: str,
) -> Category | None:
    """Update a category and return the updated record.

    Args:
        conn: An open database connection.
        category_id: The category's primary key.
        name: New display name.
        icon: New Lucide icon name.
        color: New hex color string.

    Returns:
        Updated Category, or None if the id does not exist.

    Raises:
        sqlite3.IntegrityError: If the new name conflicts with an existing category.
    """
    conn.execute(
        "UPDATE categories SET name = ?, icon = ?, color = ? WHERE id = ?",
        (name.strip(), icon, color, category_id),
    )
    return get_category(conn, category_id)


def delete_category(conn: sqlite3.Connection, category_id: int) -> None:
    """Delete a category (transactions keep a NULL category_id via ON DELETE SET NULL).

    Args:
        conn: An open database connection.
        category_id: The category's primary key.
    """
    conn.execute("DELETE FROM categories WHERE id = ?", (category_id,))


# ---------------------------------------------------------------------------
# Icons (user-editable set)
# ---------------------------------------------------------------------------


def list_icons(conn: sqlite3.Connection) -> list[Icon]:
    """Return all available icons ordered by label.

    Args:
        conn: An open database connection.

    Returns:
        List of Icon dataclasses.
    """
    rows = conn.execute(
        "SELECT id, name, label FROM icons ORDER BY label COLLATE NOCASE"
    ).fetchall()
    return [_to_icon(r) for r in rows]


def create_icon(conn: sqlite3.Connection, name: str, label: str) -> Icon:
    """Add a new icon to the available set.

    Args:
        conn: An open database connection.
        name: Lucide icon name (must be unique).
        label: German display label.

    Returns:
        The newly created Icon.

    Raises:
        sqlite3.IntegrityError: If an icon with the same name already exists.
    """
    cursor = conn.execute(
        "INSERT INTO icons (name, label) VALUES (?, ?)",
        (name.strip(), label.strip()),
    )
    row = conn.execute(
        "SELECT id, name, label FROM icons WHERE id = ?", (cursor.lastrowid,)
    ).fetchone()
    return _to_icon(row)


def delete_icon(conn: sqlite3.Connection, icon_id: int) -> None:
    """Remove an icon from the available set.

    Args:
        conn: An open database connection.
        icon_id: The icon's primary key.
    """
    conn.execute("DELETE FROM icons WHERE id = ?", (icon_id,))
