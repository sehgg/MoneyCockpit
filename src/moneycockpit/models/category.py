from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Category:
    """Represents a row from the categories table."""

    id: int
    name: str
    icon: str   # Lucide icon name, e.g. "shopping-cart"
    color: str  # Hex color, e.g. "#4CAF50"
    created_at: str


@dataclass
class Icon:
    """Represents a row from the icons table (user-editable set)."""

    id: int
    name: str   # Lucide icon name
    label: str  # German display label
