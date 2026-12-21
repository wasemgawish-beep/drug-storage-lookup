"""Validate the typed name and find the products it names (spec AC-3 to AC-8).

Only the full name matches. Leading and trailing whitespace (anything ``str.isspace``
accepts) is removed and case is ignored with ``str.casefold``. Whitespace inside the
name counts, and there is no accent, Unicode, partial, or fuzzy matching.
"""

from __future__ import annotations

from dataclasses import dataclass

from backend.clinical.data import Product

MAX_NAME_LENGTH = 100  # Unicode code points, after trimming


@dataclass(frozen=True)
class CheckedName:
    """Either a usable query (``query``) or the reason it was rejected (``error``)."""

    query: str | None
    error: str | None  # "name_required", "name_empty", "name_too_long", or None


def check_name(raw: str | None) -> CheckedName:
    """Trim and validate the ``name`` parameter. ``None`` means it was absent."""
    if raw is None:
        return CheckedName(query=None, error="name_required")
    # str.strip() with no argument removes exactly the characters str.isspace() accepts.
    trimmed = raw.strip()
    if not trimmed:
        return CheckedName(query=None, error="name_empty")
    if len(trimmed) > MAX_NAME_LENGTH:
        return CheckedName(query=None, error="name_too_long")
    return CheckedName(query=trimmed, error=None)


def find_products(products: list[Product], query: str) -> list[Product]:
    """Every product whose brand or generic name equals the query, each once.

    ``products`` is already sorted by product_id, so the result is too.
    """
    wanted = query.casefold()
    return [
        product
        for product in products
        if product.brand_name.casefold() == wanted
        or product.generic_name.casefold() == wanted
    ]
