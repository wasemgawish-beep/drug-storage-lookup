"""Decide whether a product's values are current or need a "Not re-verified" warning.

Spec AC-11 to AC-13. Stale values are warned about, never withheld. A date equal to
today is not past, matching scripts/validate_clinical_data.py.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from backend.clinical.data import OPEN, Product

CURRENT = "current"
NOT_REVERIFIED = "not_reverified"
# Reasons are always listed in this order.
BEFORE_EFFECTIVE_FROM = "before_effective_from"
AFTER_EFFECTIVE_UNTIL = "after_effective_until"
PAST_RECHECK_DATE = "past_recheck_date"


@dataclass(frozen=True)
class Freshness:
    status: str
    reasons: tuple[str, ...]
    warning: str | None
    last_verified: str
    recheck_due: str
    effective_from: str
    effective_until: str

    def as_json(self) -> dict[str, object]:
        return {
            "status": self.status,
            "reasons": list(self.reasons),
            "warning": self.warning,
            "last_verified": self.last_verified,
            "recheck_due": self.recheck_due,
            "effective_from": self.effective_from,
            "effective_until": self.effective_until,
        }


def assess(product: Product, today: dt.date) -> Freshness:
    reasons: list[str] = []
    if today < product.effective_from:
        reasons.append(BEFORE_EFFECTIVE_FROM)
    if product.effective_until is not None and today > product.effective_until:
        reasons.append(AFTER_EFFECTIVE_UNTIL)
    if today > product.recheck_date:
        reasons.append(PAST_RECHECK_DATE)

    last_verified = product.last_verified.isoformat()
    return Freshness(
        status=NOT_REVERIFIED if reasons else CURRENT,
        reasons=tuple(reasons),
        warning=f"Not re-verified since {last_verified}." if reasons else None,
        last_verified=last_verified,
        recheck_due=product.recheck_date.isoformat(),
        effective_from=product.effective_from.isoformat(),
        effective_until=(
            OPEN
            if product.effective_until is None
            else product.effective_until.isoformat()
        ),
    )
