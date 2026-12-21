"""Load the approved data file and check it can be trusted before anything is served.

The rules are the spec's AC-18 (docs/specs/eliquis-storage-lookup.md), plus the
optional after-first-use group (docs/specs/after-first-use-storage.md, ADR-0003):

1. Data file: absent -> ``data_file_missing``; any structural or format problem ->
   ``data_file_invalid``.
2. Approval, read only from the copy in the data file -> ``entry_not_approved``.

The caller (``backend.main.create_app``) runs these after checking the version labels,
so the first failing group decides the error code.
"""

from __future__ import annotations

import datetime as dt
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DISPLAY_KEYS: tuple[str, ...] = (
    "product_id",
    "brand_name",
    "generic_name",
    "dosage_form",
    "storage_statement",
    "storage_temperature_range",
    "storage_excursion",
    "do_not_freeze",
    "protect_from_light",
    "protect_from_moisture",
    "label_url",
    "label_version",
)
APPROVAL_KEYS: tuple[str, ...] = (
    "entry_status",
    "entry_verification",
    "effective_from",
    "effective_until",
    "recheck_date",
)
DATA_KEYS: tuple[str, ...] = DISPLAY_KEYS + APPROVAL_KEYS

# Optional group (ADR-0003): a record carries all three or none of them.
AFTER_FIRST_USE_STATEMENT = "after_first_use_statement"
AFTER_FIRST_USE_EXCERPT_KEYS: tuple[str, ...] = (
    "after_first_use_temperature_range",
    "after_first_use_duration",
)
OPTIONAL_KEYS: tuple[str, ...] = (
    AFTER_FIRST_USE_STATEMENT,
    *AFTER_FIRST_USE_EXCERPT_KEYS,
)

# Keys of each answer: the 12 display keys, with the 3 optional keys after
# protect_from_moisture (null when the record doesn't carry them).
_BEFORE_OPTIONAL = DISPLAY_KEYS.index("protect_from_moisture") + 1
RESULT_KEYS: tuple[str, ...] = (
    DISPLAY_KEYS[:_BEFORE_OPTIONAL] + OPTIONAL_KEYS + DISPLAY_KEYS[_BEFORE_OPTIONAL:]
)

REQUIRED_TEXT_KEYS: tuple[str, ...] = (
    "product_id",
    "brand_name",
    "generic_name",
    "dosage_form",
    "storage_statement",
    "storage_temperature_range",
    "label_url",
    "label_version",
)
NULLABLE_STORAGE_KEYS: tuple[str, ...] = (
    "storage_excursion",
    "do_not_freeze",
    "protect_from_light",
    "protect_from_moisture",
)
# Every storage component must be a word-for-word excerpt of the storage statement.
STORAGE_COMPONENT_KEYS: tuple[str, ...] = (
    "storage_temperature_range",
    *NULLABLE_STORAGE_KEYS,
)

STATUSES = frozenset({"Draft", "Approved", "Expired", "Replaced"})
APPROVED_STATUS = "Approved"
UNVERIFIED = "UNVERIFIED"
OPEN = "open"

_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
_APPROVED_VERIFICATION_RE = re.compile(r"Approved by Founder (\d{4}-\d{2}-\d{2})")


class DataFileError(Exception):
    """The data file can't be trusted. ``code`` is one of the AC-18 error codes."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


@dataclass(frozen=True)
class Product:
    """One approved product record, with its freshness dates parsed."""

    display: dict[
        str, str | None
    ]  # RESULT_KEYS: copied unchanged, optional ones null if absent
    product_id: str
    brand_name: str
    generic_name: str
    last_verified: dt.date  # the date in entry_verification
    effective_from: dt.date
    effective_until: dt.date | None  # None means "open"
    recheck_date: dt.date


def load_products(data_file: Path) -> list[Product]:
    """Read, check, and approve the data file. Returns products sorted by product_id.

    Raises ``DataFileError`` with ``data_file_missing``, ``data_file_invalid`` or
    ``entry_not_approved``. Format checks run on every record before the approval
    check, so a malformed file is always reported as ``data_file_invalid``.
    """
    if not data_file.is_file():
        raise DataFileError("data_file_missing", f"no data file at {data_file}")
    try:
        text = data_file.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise DataFileError("data_file_invalid", f"cannot read the data file ({error})")
    try:
        data = json.loads(text)
    except json.JSONDecodeError as error:
        raise DataFileError("data_file_invalid", f"not valid JSON ({error})")

    records, field_entries = _check_top_level(data)
    for index, record in enumerate(records):
        _check_record(index, record)
    _check_unique_ids(records)
    _check_field_entries(field_entries, records)

    _check_approval(records, field_entries)
    products = [_to_product(record) for record in records]
    return sorted(products, key=lambda product: product.product_id)


def _invalid(message: str) -> DataFileError:
    return DataFileError("data_file_invalid", message)


def _check_top_level(data: Any) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if not isinstance(data, dict) or set(data) != {"field_entries", "records"}:
        raise _invalid(
            "the top level must be an object with exactly the keys "
            "'field_entries' and 'records'"
        )
    records = data["records"]
    if not isinstance(records, list) or not records:
        raise _invalid("'records' must be a non-empty list")
    for index, record in enumerate(records):
        if not isinstance(record, dict):
            raise _invalid(f"record {index} is not an object")
    field_entries = data["field_entries"]
    if not isinstance(field_entries, dict):
        raise _invalid("'field_entries' must be an object")
    return records, field_entries


def _check_record(index: int, record: dict[str, Any]) -> None:
    where = f"record {index}"
    missing = set(DATA_KEYS) - set(record)
    extra = set(record) - set(DATA_KEYS) - set(OPTIONAL_KEYS)
    if missing or extra:
        raise _invalid(
            f"{where} must have exactly the 17 data keys, optionally plus the 3 "
            f"after-first-use keys (missing: {sorted(missing)}, extra: {sorted(extra)})"
        )
    optional_present = [key for key in OPTIONAL_KEYS if key in record]
    if optional_present and len(optional_present) != len(OPTIONAL_KEYS):
        raise _invalid(
            f"{where} must carry all 3 after-first-use keys or none "
            f"(has only: {optional_present})"
        )

    for key in REQUIRED_TEXT_KEYS:
        value = record[key]
        if not isinstance(value, str) or not value or value != value.strip():
            raise _invalid(
                f"{where}: '{key}' must be non-empty text with no leading or "
                "trailing whitespace"
            )
    for key in NULLABLE_STORAGE_KEYS:
        value = record[key]
        if value is not None and (not isinstance(value, str) or not value):
            raise _invalid(f"{where}: '{key}' must be non-empty text or null")

    statement: str = record["storage_statement"]
    for key in STORAGE_COMPONENT_KEYS:
        value = record[key]
        if value is not None and value not in statement:
            raise _invalid(
                f"{where}: '{key}' does not appear exactly inside 'storage_statement'"
            )

    if optional_present:
        _check_after_first_use(where, record)

    if not record["label_url"].startswith("https://"):
        raise _invalid(f"{where}: 'label_url' must start with https://")

    _check_status(where, "entry_status", record["entry_status"])
    _check_verification(where, "entry_verification", record["entry_verification"])
    effective_from = _parse_date(where, "effective_from", record["effective_from"])
    _parse_date(where, "recheck_date", record["recheck_date"])
    effective_until = _parse_until(where, record["effective_until"])
    if effective_until is not None and effective_until < effective_from:
        raise _invalid(f"{where}: 'effective_until' is before 'effective_from'")


def _check_after_first_use(where: str, record: dict[str, Any]) -> None:
    """The group's own rules. Excerpts are checked against its own statement only."""
    statement = record[AFTER_FIRST_USE_STATEMENT]
    if (
        not isinstance(statement, str)
        or not statement
        or statement != statement.strip()
    ):
        raise _invalid(
            f"{where}: '{AFTER_FIRST_USE_STATEMENT}' must be non-empty text with no "
            "leading or trailing whitespace"
        )
    for key in AFTER_FIRST_USE_EXCERPT_KEYS:
        value = record[key]
        if value is None:
            continue
        if not isinstance(value, str) or not value:
            raise _invalid(f"{where}: '{key}' must be non-empty text or null")
        if value not in statement:
            raise _invalid(
                f"{where}: '{key}' does not appear exactly inside "
                f"'{AFTER_FIRST_USE_STATEMENT}'"
            )


def _check_unique_ids(records: list[dict[str, Any]]) -> None:
    seen: set[str] = set()
    for record in records:
        product_id: str = record["product_id"]
        if product_id in seen:
            raise _invalid(f"product_id '{product_id}' appears more than once")
        seen.add(product_id)


def _check_field_entries(
    field_entries: dict[str, Any], records: list[dict[str, Any]]
) -> None:
    # The 17 data keys, plus each optional key that at least one record carries.
    used_optional = {
        key for record in records for key in OPTIONAL_KEYS if key in record
    }
    expected = set(DATA_KEYS) | used_optional
    missing = expected - set(field_entries)
    extra = set(field_entries) - expected
    if missing or extra:
        raise _invalid(
            "'field_entries' must have exactly the 17 data keys plus each "
            "after-first-use key a record carries "
            f"(missing: {sorted(missing)}, extra: {sorted(extra)})"
        )
    for key, entry in field_entries.items():
        where = f"field_entries['{key}']"
        if not isinstance(entry, dict) or set(entry) != {"status", "verification"}:
            raise _invalid(
                f"{where} must be an object with exactly 'status' and 'verification'"
            )
        _check_status(where, "status", entry["status"])
        _check_verification(where, "verification", entry["verification"])


def _check_status(where: str, key: str, value: Any) -> None:
    # Check the type first: a list or object can't be tested for set membership.
    if not isinstance(value, str) or value not in STATUSES:
        raise _invalid(f"{where}: '{key}' must be one of {sorted(STATUSES)}")


def _check_verification(where: str, key: str, value: Any) -> None:
    if value == UNVERIFIED:
        return
    if _approval_date(value) is None:
        raise _invalid(
            f"{where}: '{key}' must be UNVERIFIED or 'Approved by Founder YYYY-MM-DD'"
        )


def _approval_date(value: Any) -> dt.date | None:
    """The date in 'Approved by Founder YYYY-MM-DD', or None if it isn't that."""
    if not isinstance(value, str):
        return None
    match = _APPROVED_VERIFICATION_RE.fullmatch(value)
    if match is None:
        return None
    return _real_date(match.group(1))


def _real_date(text: str) -> dt.date | None:
    # The regex enforces YYYY-MM-DD; fromisoformat alone would also accept other
    # ISO forms such as 20260817. It rejects impossible dates such as 2026-02-30.
    if not _DATE_RE.fullmatch(text):
        return None
    try:
        return dt.date.fromisoformat(text)
    except ValueError:
        return None


def _parse_date(where: str, key: str, value: Any) -> dt.date:
    date = _real_date(value) if isinstance(value, str) else None
    if date is None:
        raise _invalid(f"{where}: '{key}' must be a YYYY-MM-DD date")
    return date


def _parse_until(where: str, value: Any) -> dt.date | None:
    if value == OPEN:
        return None
    date = _real_date(value) if isinstance(value, str) else None
    if date is None:
        raise _invalid(
            f"{where}: 'effective_until' must be a YYYY-MM-DD date or 'open'"
        )
    return date


def _is_approved(status: Any, verification: Any) -> bool:
    return status == APPROVED_STATUS and _approval_date(verification) is not None


def _check_approval(
    records: list[dict[str, Any]], field_entries: dict[str, Any]
) -> None:
    for record in records:
        if not _is_approved(record["entry_status"], record["entry_verification"]):
            raise DataFileError(
                "entry_not_approved",
                f"product '{record['product_id']}' is not Approved by Founder",
            )
    for key, entry in field_entries.items():
        if not _is_approved(entry["status"], entry["verification"]):
            raise DataFileError(
                "entry_not_approved", f"field entry '{key}' is not Approved by Founder"
            )


def _to_product(record: dict[str, Any]) -> Product:
    """Build a Product. Only called after every check above has passed."""
    where = f"product '{record['product_id']}'"
    last_verified = _approval_date(record["entry_verification"])
    if last_verified is None:  # unreachable: the approval check passed
        raise DataFileError("entry_not_approved", f"{where} has no approval date")
    return Product(
        display={key: record.get(key) for key in RESULT_KEYS},
        product_id=record["product_id"],
        brand_name=record["brand_name"],
        generic_name=record["generic_name"],
        last_verified=last_verified,
        effective_from=_parse_date(where, "effective_from", record["effective_from"]),
        effective_until=_parse_until(where, record["effective_until"]),
        recheck_date=_parse_date(where, "recheck_date", record["recheck_date"]),
    )
