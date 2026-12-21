"""Unit tests for name validation and matching (backend/clinical/lookup.py)."""

from __future__ import annotations

import dataclasses
import sys
from pathlib import Path

import pytest

from backend.clinical.data import Product, load_products
from backend.clinical.lookup import MAX_NAME_LENGTH, check_name, find_products

REAL_DATA_FILE = (
    Path(__file__).resolve().parents[2] / "docs" / "clinical" / "data" / "storage.json"
)
ALL_WHITESPACE = [chr(c) for c in range(sys.maxunicode + 1) if chr(c).isspace()]


def _real_product() -> Product:
    return load_products(REAL_DATA_FILE)[0]


def test_absent_name_is_required() -> None:
    checked = check_name(None)
    assert (checked.query, checked.error) == (None, "name_required")


@pytest.mark.parametrize("space", ALL_WHITESPACE, ids=lambda c: f"U+{ord(c):04X}")
def test_every_isspace_character_is_trimmed_and_alone_is_empty(space: str) -> None:
    assert check_name(f"{space}x{space}").query == "x"
    assert check_name(space * 3).error == "name_empty"


def test_inside_whitespace_is_kept() -> None:
    assert check_name("  a \t b  ").query == "a \t b"


def test_length_limit_counts_code_points_after_trimming() -> None:
    assert check_name(" " + "é" * MAX_NAME_LENGTH + " ").error is None
    assert check_name("é" * (MAX_NAME_LENGTH + 1)).error == "name_too_long"


def test_brand_and_generic_names_match_ignoring_case() -> None:
    product = _real_product()
    for name in (product.brand_name, product.generic_name):
        assert find_products([product], name.swapcase()) == [product]


def test_partial_name_does_not_match() -> None:
    product = _real_product()
    assert find_products([product], product.brand_name[:-1]) == []
    assert find_products([product], product.brand_name + "x") == []


def test_case_folding_uses_casefold_not_lower() -> None:
    # "ß".lower() is "ß" but "ß".casefold() is "ss", so only casefold matches.
    product = dataclasses.replace(_real_product(), brand_name="Straße")
    assert find_products([product], "STRASSE") == [product]


def test_product_whose_brand_equals_generic_is_returned_once() -> None:
    real = _real_product()
    product = dataclasses.replace(real, generic_name=real.brand_name)
    assert find_products([product], real.brand_name) == [product]


def test_every_matching_product_is_returned_in_input_order() -> None:
    real = _real_product()
    first = dataclasses.replace(real, product_id="a")
    second = dataclasses.replace(real, product_id="b")
    other = dataclasses.replace(
        real, product_id="c", brand_name="other-brand", generic_name="other-generic"
    )
    assert find_products([first, second, other], real.generic_name) == [first, second]
