"""Unit tests for loading and checking the data file (backend/clinical/data.py).

These cover rules the acceptance tests don't reach directly: strict date formats,
the approval check applied to every record and every field entry (not just the
first), and format errors winning over approval errors in any record.
All clinical values come from the real data file; none are written here.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest

from backend.clinical.data import (
    DATA_KEYS,
    DISPLAY_KEYS,
    OPTIONAL_KEYS,
    DataFileError,
    load_products,
)

REAL_DATA_FILE = (
    Path(__file__).resolve().parents[2] / "docs" / "clinical" / "data" / "storage.json"
)


def _real_data() -> dict[str, Any]:
    return json.loads(REAL_DATA_FILE.read_text(encoding="utf-8"))


def _write(tmp_path: Path, data: Any) -> Path:
    path = tmp_path / "storage.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def _error_code(tmp_path: Path, data: Any) -> str:
    with pytest.raises(DataFileError) as caught:
        load_products(_write(tmp_path, data))
    return caught.value.code


def _two_records() -> dict[str, Any]:
    """The real record plus an exact copy under another product_id."""
    data = _real_data()
    second = copy.deepcopy(data["records"][0])
    second["product_id"] = "test-copy-z"
    data["records"].append(second)
    return data


def test_real_file_loads_with_display_values_unchanged() -> None:
    data = _real_data()
    products = load_products(REAL_DATA_FILE)
    assert [p.product_id for p in products] == sorted(
        r["product_id"] for r in data["records"]
    )
    by_id = {r["product_id"]: r for r in data["records"]}
    for product in products:
        record = by_id[product.product_id]
        assert {k: product.display[k] for k in DISPLAY_KEYS} == {
            k: record[k] for k in DISPLAY_KEYS
        }
        # The optional after-first-use keys are always present: copied when the
        # record carries them, None when it doesn't.
        assert set(product.display) == set(DISPLAY_KEYS) | set(OPTIONAL_KEYS)
        for key in OPTIONAL_KEYS:
            assert product.display[key] == record.get(key)


def test_products_are_sorted_by_product_id_whatever_the_file_order(
    tmp_path: Path,
) -> None:
    data = _two_records()
    data["records"].reverse()
    ids = [p.product_id for p in load_products(_write(tmp_path, data))]
    assert ids == sorted(ids)


def test_directory_in_place_of_the_file_is_missing(tmp_path: Path) -> None:
    folder = tmp_path / "storage.json"
    folder.mkdir()
    with pytest.raises(DataFileError) as caught:
        load_products(folder)
    assert caught.value.code == "data_file_missing"


def test_non_utf8_file_is_invalid(tmp_path: Path) -> None:
    path = tmp_path / "storage.json"
    path.write_bytes(b'{"records": "\xff"}')
    with pytest.raises(DataFileError) as caught:
        load_products(path)
    assert caught.value.code == "data_file_invalid"


@pytest.mark.parametrize(
    ("key", "value"),
    [
        # ISO forms that date.fromisoformat accepts but the spec's YYYY-MM-DD does not.
        ("effective_from", "20260817"),
        ("recheck_date", "2027-W11-6"),
        ("effective_until", "2026-8-17"),
        ("recheck_date", "2026-02-30"),  # impossible date
        ("entry_status", "approved"),  # status is exact, not case-insensitive
        ("brand_name", True),  # a boolean is not text
        ("storage_excursion", ["a list"]),
    ],
)
def test_malformed_values_are_invalid(tmp_path: Path, key: str, value: Any) -> None:
    data = _real_data()
    data["records"][0][key] = value
    assert _error_code(tmp_path, data) == "data_file_invalid"


@pytest.mark.parametrize(
    "verification",
    [
        "Approved by Founder 2026-12-20 ",  # trailing space
        "approved by founder 2026-12-20",
        "Approved by Founder 2026-12-20 and someone else",
        "UNVERIFIED ",
    ],
)
def test_verification_must_match_exactly(tmp_path: Path, verification: str) -> None:
    data = _real_data()
    data["records"][0]["entry_verification"] = verification
    assert _error_code(tmp_path, data) == "data_file_invalid"


def test_effective_until_equal_to_effective_from_is_allowed(tmp_path: Path) -> None:
    data = _real_data()
    record = data["records"][0]
    record["effective_until"] = record["effective_from"]
    # Find the changed record by product_id: the file may hold other records.
    products = {p.product_id: p for p in load_products(_write(tmp_path, data))}
    product = products[record["product_id"]]
    assert product.effective_until == product.effective_from


def test_approval_is_checked_on_every_record_not_just_the_first(
    tmp_path: Path,
) -> None:
    data = _two_records()
    data["records"][1]["entry_status"] = "Draft"
    assert _error_code(tmp_path, data) == "entry_not_approved"


@pytest.mark.parametrize("key", DATA_KEYS)
def test_approval_is_checked_on_every_field_entry(tmp_path: Path, key: str) -> None:
    data = _real_data()
    data["field_entries"][key]["status"] = "Expired"
    assert _error_code(tmp_path, data) == "entry_not_approved"


def test_format_error_in_a_later_record_beats_an_earlier_approval_error(
    tmp_path: Path,
) -> None:
    data = _two_records()
    data["records"][0]["entry_status"] = "Draft"
    data["records"][1]["label_url"] = data["records"][1]["label_url"].replace(
        "https://", "http://", 1
    )
    assert _error_code(tmp_path, data) == "data_file_invalid"


def test_unverified_but_approved_status_is_not_approved(tmp_path: Path) -> None:
    data = _real_data()
    data["records"][0]["entry_verification"] = "UNVERIFIED"
    assert _error_code(tmp_path, data) == "entry_not_approved"


# Regression (Codex review of PR #2, P1): a list or object where a status or
# verification belongs crashed with TypeError instead of data_file_invalid.
NON_TEXT_VALUES = [["Approved"], {"status": "Approved"}, None, 1]


@pytest.mark.parametrize("value", NON_TEXT_VALUES, ids=repr)
@pytest.mark.parametrize("key", ["entry_status", "entry_verification"])
def test_non_text_record_approval_value_is_invalid(
    tmp_path: Path, key: str, value: Any
) -> None:
    data = _real_data()
    data["records"][0][key] = value
    assert _error_code(tmp_path, data) == "data_file_invalid"


@pytest.mark.parametrize("value", NON_TEXT_VALUES, ids=repr)
@pytest.mark.parametrize("key", ["status", "verification"])
def test_non_text_field_entry_value_is_invalid(
    tmp_path: Path, key: str, value: Any
) -> None:
    data = _real_data()
    data["field_entries"]["brand_name"][key] = value
    assert _error_code(tmp_path, data) == "data_file_invalid"
