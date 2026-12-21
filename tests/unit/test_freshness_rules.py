"""Unit tests for the freshness rules (backend/clinical/freshness.py).

Exact boundary days, and every pair of reasons that can occur together, in the
spec's fixed order. Dates are derived from the real record, never written here.
"""

from __future__ import annotations

import dataclasses
import datetime as dt
from pathlib import Path

from backend.clinical.data import Product, load_products
from backend.clinical.freshness import assess

REAL_DATA_FILE = (
    Path(__file__).resolve().parents[2] / "docs" / "clinical" / "data" / "storage.json"
)
DAY = dt.timedelta(days=1)


def _product(**changes: object) -> Product:
    return dataclasses.replace(load_products(REAL_DATA_FILE)[0], **changes)


def test_effective_from_day_is_current_and_day_before_is_not() -> None:
    product = _product()
    assert assess(product, product.effective_from).reasons == ()
    assert assess(product, product.effective_from - DAY).reasons == (
        "before_effective_from",
    )


def test_effective_until_day_is_current_and_day_after_is_not() -> None:
    product = _product()
    product = _product(effective_until=product.effective_from + DAY)
    until = product.effective_from + DAY
    assert assess(product, until).reasons == ()
    assert assess(product, until + DAY).reasons == ("after_effective_until",)


def test_recheck_day_is_current_and_day_after_is_not() -> None:
    product = _product()
    assert assess(product, product.recheck_date).status == "current"
    after = assess(product, product.recheck_date + DAY)
    assert after.status == "not_reverified"
    assert after.reasons == ("past_recheck_date",)


def test_open_effective_until_never_expires() -> None:
    product = _product(effective_until=None)
    far_future = product.recheck_date + dt.timedelta(days=36500)
    assert "after_effective_until" not in assess(product, far_future).reasons
    assert assess(product, far_future).effective_until == "open"


def test_before_effective_from_and_past_recheck_in_fixed_order() -> None:
    base = _product()
    # A re-check date before the start date lets both apply on the same day.
    product = _product(recheck_date=base.effective_from - DAY * 3)
    today = base.effective_from - DAY
    assert assess(product, today).reasons == (
        "before_effective_from",
        "past_recheck_date",
    )


def test_after_effective_until_and_past_recheck_in_fixed_order() -> None:
    base = _product()
    product = _product(effective_until=base.effective_from)
    assert assess(product, base.recheck_date + DAY).reasons == (
        "after_effective_until",
        "past_recheck_date",
    )


def test_warning_names_the_approval_date_only_when_not_current() -> None:
    product = _product()
    current = assess(product, product.recheck_date)
    stale = assess(product, product.recheck_date + DAY)
    assert current.warning is None
    assert (
        stale.warning == f"Not re-verified since {product.last_verified.isoformat()}."
    )
    assert stale.last_verified == product.last_verified.isoformat()
