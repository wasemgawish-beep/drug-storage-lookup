"""Unit tests for the optional after-first-use group in backend/clinical/data.py.

Spec: docs/specs/after-first-use-storage.md (ADR-0003). These cover what the
acceptance tests don't reach directly: the group rule on a record other than the
first, field_entries following whichever records use the group, the answer's key
order, a group whose excerpts are both null, and a format error in the group
beating an approval error elsewhere.

No clinical value is written here. Every value is copied from the real Eliquis
record, as the spec's structural test copy does.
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
    RESULT_KEYS,
    DataFileError,
    load_products,
)

REAL_DATA_FILE = (
    Path(__file__).resolve().parents[2] / "docs" / "clinical" / "data" / "storage.json"
)
STATEMENT, TEMPERATURE, DURATION = OPTIONAL_KEYS


def _eliquis_only() -> dict[str, Any]:
    """The real file filtered to the Eliquis record and the 17 core field entries."""
    data = json.loads(REAL_DATA_FILE.read_text(encoding="utf-8"))
    return {
        "field_entries": {k: data["field_entries"][k] for k in DATA_KEYS},
        "records": [r for r in data["records"] if r["product_id"] == "eliquis-tablet"],
    }


def _with_group(
    data: dict[str, Any], product_id: str = "test-copy-a"
) -> dict[str, Any]:
    """Add a copy of the Eliquis record that carries the group, plus its entries."""
    copied = copy.deepcopy(data["records"][0])
    copied["product_id"] = product_id
    copied[STATEMENT] = copied["storage_statement"]
    copied[TEMPERATURE] = copied["storage_temperature_range"]
    copied[DURATION] = None
    data["records"].append(copied)
    for key in OPTIONAL_KEYS:
        data["field_entries"][key] = copy.deepcopy(
            data["field_entries"]["storage_statement"]
        )
    return data


def _write(tmp_path: Path, data: Any) -> Path:
    path = tmp_path / "storage.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def _error_code(tmp_path: Path, data: Any) -> str:
    with pytest.raises(DataFileError) as caught:
        load_products(_write(tmp_path, data))
    return caught.value.code


def test_answer_keys_put_the_group_after_protect_from_moisture() -> None:
    # Interface contract: the 3 keys follow protect_from_moisture; the 12 keep order.
    index = RESULT_KEYS.index("protect_from_moisture")
    assert RESULT_KEYS[index + 1 : index + 4] == OPTIONAL_KEYS
    assert tuple(k for k in RESULT_KEYS if k not in OPTIONAL_KEYS) == DISPLAY_KEYS


def test_record_without_the_group_answers_null_for_all_three(tmp_path: Path) -> None:
    (product,) = load_products(_write(tmp_path, _eliquis_only()))
    assert [product.display[k] for k in OPTIONAL_KEYS] == [None, None, None]
    assert list(product.display) == list(RESULT_KEYS)


def test_group_values_are_copied_unchanged(tmp_path: Path) -> None:
    data = _with_group(_eliquis_only())
    copied = data["records"][1]
    products = {p.product_id: p for p in load_products(_write(tmp_path, data))}
    assert {k: products["test-copy-a"].display[k] for k in OPTIONAL_KEYS} == {
        k: copied[k] for k in OPTIONAL_KEYS
    }
    assert [products["eliquis-tablet"].display[k] for k in OPTIONAL_KEYS] == [
        None,
        None,
        None,
    ]


def test_both_excerpts_null_is_allowed(tmp_path: Path) -> None:
    data = _with_group(_eliquis_only())
    data["records"][1][TEMPERATURE] = None
    products = {p.product_id: p for p in load_products(_write(tmp_path, data))}
    display = products["test-copy-a"].display
    assert display[STATEMENT] == data["records"][1][STATEMENT]
    assert display[TEMPERATURE] is None and display[DURATION] is None


def test_excerpt_equal_to_the_whole_statement_is_allowed(tmp_path: Path) -> None:
    data = _with_group(_eliquis_only())
    data["records"][1][DURATION] = data["records"][1][STATEMENT]
    assert len(load_products(_write(tmp_path, data))) == 2


@pytest.mark.parametrize("missing", OPTIONAL_KEYS)
def test_partial_group_on_a_later_record_is_invalid(
    tmp_path: Path, missing: str
) -> None:
    # The group rule applies to every record, not only records[0].
    data = _with_group(_eliquis_only())
    del data["records"][1][missing]
    assert _error_code(tmp_path, data) == "data_file_invalid"


@pytest.mark.parametrize("value", ["   ", "\tx", True, ["x"], {"x": 1}])
def test_bad_statement_values_are_invalid(tmp_path: Path, value: Any) -> None:
    data = _with_group(_eliquis_only())
    data["records"][1][STATEMENT] = value
    assert _error_code(tmp_path, data) == "data_file_invalid"


@pytest.mark.parametrize("key", [TEMPERATURE, DURATION])
@pytest.mark.parametrize("value", [False, ["x"], {"x": 1}])
def test_non_text_excerpts_are_invalid(tmp_path: Path, key: str, value: Any) -> None:
    data = _with_group(_eliquis_only())
    data["records"][1][key] = value
    assert _error_code(tmp_path, data) == "data_file_invalid"


def test_excerpt_is_not_checked_against_storage_statement(tmp_path: Path) -> None:
    # An excerpt of storage_statement that isn't inside the after-first-use
    # statement is refused, whichever statement it came from.
    data = _with_group(_eliquis_only())
    copied = data["records"][1]
    copied[STATEMENT] = copied["storage_temperature_range"]
    copied[DURATION] = copied["storage_statement"]
    assert copied[DURATION] not in copied[STATEMENT]
    assert _error_code(tmp_path, data) == "data_file_invalid"


def test_field_entries_follow_any_record_that_uses_the_group(tmp_path: Path) -> None:
    # Only one of two records uses the group; its entries are still required.
    data = _with_group(_eliquis_only())
    assert len(load_products(_write(tmp_path, data))) == 2
    del data["field_entries"][TEMPERATURE]
    assert _error_code(tmp_path, data) == "data_file_invalid"


def test_group_entries_left_behind_after_removing_the_record_are_invalid(
    tmp_path: Path,
) -> None:
    # Eliquis AC-8's case: records replaced, the group's entries kept by mistake.
    data = _with_group(_eliquis_only())
    data["records"] = data["records"][:1]
    assert _error_code(tmp_path, data) == "data_file_invalid"


def test_group_format_error_in_later_record_beats_earlier_approval_error(
    tmp_path: Path,
) -> None:
    data = _with_group(_eliquis_only())
    data["records"][0]["entry_status"] = "Draft"
    data["records"][1][TEMPERATURE] = data["records"][1][STATEMENT] + "X"
    assert _error_code(tmp_path, data) == "data_file_invalid"


@pytest.mark.parametrize("key", OPTIONAL_KEYS)
def test_every_group_field_entry_must_be_approved(tmp_path: Path, key: str) -> None:
    data = _with_group(_eliquis_only())
    data["field_entries"][key]["status"] = "Draft"
    assert _error_code(tmp_path, data) == "entry_not_approved"
