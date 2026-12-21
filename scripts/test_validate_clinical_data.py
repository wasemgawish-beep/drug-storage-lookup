"""Tests for the clinical data checker's approval-copy comparison.

They run the real checker (scripts/validate_clinical_data.py) against temporary
clinical files, so breaking or removing the comparison makes them fail. They
use only made-up placeholder values, never real clinical data.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from collections.abc import Callable
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

SCRIPT = Path(__file__).resolve().parent / "validate_clinical_data.py"

APPROVED = "Approved by Founder 2026-01-10"
HEADER = (
    "| Field / rule | Plain-language meaning | Allowed values or format | Source "
    "| Effective from | Effective until | Status | Verification | Re-check |\n"
    "|---|---|---|---|---|---|---|---|---|\n"
)
PRODUCT_ROW = (
    "| test-product | Placeholder product entry | one record | Placeholder source v1 "
    "| 2026-01-01 | open | Approved | "
    + APPROVED
    + " | Every 90 days. Next: 2026-04-10 |\n"
)
FIELDS = [
    "product_id",
    "brand_name",
    "entry_status",
    "entry_verification",
    "effective_from",
    "effective_until",
    "recheck_date",
]


def _field_row(name: str) -> str:
    return (
        f"| {name} | Placeholder field | text | Placeholder spec | 2026-01-01 | open "
        f"| Approved | {APPROVED} | not needed: defines a format |\n"
    )


def _good_data() -> dict[str, Any]:
    return {
        "field_entries": {
            name: {"status": "Approved", "verification": APPROVED} for name in FIELDS
        },
        "records": [
            {
                "product_id": "test-product",
                "brand_name": "TESTBRAND",
                "entry_status": "Approved",
                "entry_verification": APPROVED,
                "effective_from": "2026-01-01",
                "effective_until": "open",
                "recheck_date": "2026-04-10",
            }
        ],
    }


@pytest.fixture
def checker(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """The real checker, pointed at a temporary docs/clinical folder."""
    spec = importlib.util.spec_from_file_location("validate_clinical_data", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    clinical = tmp_path / "docs" / "clinical"
    (clinical / "data").mkdir(parents=True)
    monkeypatch.setattr(module, "CLINICAL", clinical)
    monkeypatch.setattr(module, "DICTIONARY", clinical / "DATA_DICTIONARY.md")
    monkeypatch.setattr(module, "GOLDEN_DIR", clinical / "golden_sets")
    monkeypatch.setattr(module, "DATA_DIR", clinical / "data")
    return module


def _run(
    checker: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    data: dict[str, Any],
    dictionary: str | None = None,
) -> tuple[int, list[str]]:
    if dictionary is None:
        dictionary = HEADER + PRODUCT_ROW + "".join(_field_row(f) for f in FIELDS)
    checker.DICTIONARY.write_text(dictionary, encoding="utf-8")
    (checker.DATA_DIR / "storage.json").write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setattr(
        sys, "argv", ["validate_clinical_data.py", "--today", "2026-02-01"]
    )
    rep = checker.Report()
    rows = checker.read_dictionary(rep)
    checker.check_approval_copies(rows, rep)
    return checker.main(), rep.errors


Change = Callable[[dict[str, Any]], None]


def test_matching_copy_passes(
    checker: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    code, errors = _run(checker, monkeypatch, _good_data())
    assert (code, errors) == (0, [])


def test_draft_values_pass_when_both_files_agree(
    checker: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    data = _good_data()
    data["records"][0]["entry_status"] = "Draft"
    data["records"][0]["entry_verification"] = "UNVERIFIED"
    dictionary = (
        HEADER
        + PRODUCT_ROW.replace("| Approved | " + APPROVED, "| Draft | UNVERIFIED")
        + "".join(_field_row(f) for f in FIELDS)
    )
    code, errors = _run(checker, monkeypatch, data, dictionary)
    assert (code, errors) == (0, [])


def _set(path: tuple[Any, ...], value: Any) -> Change:
    def change(data: dict[str, Any]) -> None:
        target: Any = data
        for step in path[:-1]:
            target = target[step]
        target[path[-1]] = value

    return change


def _delete(path: tuple[Any, ...]) -> Change:
    def change(data: dict[str, Any]) -> None:
        target: Any = data
        for step in path[:-1]:
            target = target[step]
        del target[path[-1]]

    return change


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        (_set(("records", 0, "entry_status"), "Expired"), "entry_status differs"),
        (
            _set(("records", 0, "entry_verification"), "UNVERIFIED"),
            "entry_verification differs",
        ),
        (
            _set(("records", 0, "effective_from"), "2026-01-02"),
            "effective_from differs",
        ),
        (
            _set(("records", 0, "effective_until"), "2026-12-31"),
            "effective_until differs",
        ),
        (_set(("records", 0, "recheck_date"), "2026-04-11"), "recheck_date differs"),
        (_set(("records", 0, "entry_status"), ["Approved"]), "entry_status differs"),
        (_delete(("records", 0, "recheck_date")), 'no "recheck_date" copy'),
        (_set(("records", 0, "product_id"), "other-product"), "has no product entry"),
        (
            _set(("field_entries", "brand_name", "status"), "Replaced"),
            'field_entries["brand_name"] status',
        ),
        (
            _set(("field_entries", "brand_name", "verification"), "UNVERIFIED"),
            'field_entries["brand_name"] verification',
        ),
        (_delete(("field_entries", "brand_name")), '"brand_name" has no copy'),
        (_delete(("field_entries",)), 'no "field_entries" object'),
    ],
)
def test_each_kind_of_mismatch_fails_the_check(
    checker: ModuleType, monkeypatch: pytest.MonkeyPatch, change: Change, expected: str
) -> None:
    data = _good_data()
    change(data)
    code, errors = _run(checker, monkeypatch, data)
    assert code == 1
    assert any(expected in e for e in errors), errors


def test_a_dictionary_side_change_also_fails(
    checker: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    dictionary = (
        HEADER
        + PRODUCT_ROW.replace("Next: 2026-04-10", "Next: 2026-05-01")
        + "".join(_field_row(f) for f in FIELDS)
    )
    code, errors = _run(checker, monkeypatch, _good_data(), dictionary)
    assert code == 1
    assert any("recheck_date differs" in e for e in errors), errors


def test_files_without_the_copy_are_not_compared(
    checker: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    checker.DICTIONARY.write_text(HEADER + _field_row("product_id"), encoding="utf-8")
    (checker.DATA_DIR / "plain.json").write_text(
        '[{"product_id": "x"}]', encoding="utf-8"
    )
    rep = checker.Report()
    checker.check_approval_copies(checker.read_dictionary(rep), rep)
    assert rep.errors == []
