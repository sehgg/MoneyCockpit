"""Tiny helpers shared between routers for form-data parsing."""

from __future__ import annotations


def int_or_none(value: str | None) -> int | None:
    """Convert a form string to ``int`` or ``None`` if blank.

    HTML form fields submit empty strings rather than absent values when their
    select has no chosen option. Routers use this to coerce optional foreign-key
    fields ("", "0", "  ") to a true ``None`` so the service layer keeps clean
    typing.

    Args:
        value: Raw form value, possibly ``None``, blank, or an integer string.

    Returns:
        The parsed integer, or ``None`` if the value is missing or blank.
    """
    if value is None:
        return None
    stripped = value.strip()
    return int(stripped) if stripped else None
