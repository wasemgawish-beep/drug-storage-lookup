"""The approval copy in storage.json must equal DATA_DICTIONARY.md (ADR-0002, item b).

The app trusts the copy and never opens the dictionary, so this test (and, once the
Founder extends it, scripts/validate_clinical_data.py) is what keeps them equal. It
does NOT require approval: it passes while entries are Draft, as long as the two
files agree. Its comparison code lives here, not in backend/, and parses the
dictionary the way the validator does.

Comparison rules (spec "Constraints and non-negotiables in play", item b):
- Status: case-insensitive; Verification: trimmed text;
- Effective from: as a date; Effective until: trimmed text, "open" case-insensitive;
- recheck_date: the last YYYY-MM-DD in the Re-check cell;
- every record has a product entry, and every data key has a field entry.
"""

from __future__ import annotations

import copy
import datetime as dt
import json
import re
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
DICTIONARY = REPO_ROOT / "docs" / "clinical" / "DATA_DICTIONARY.md"
DATA_FILE = REPO_ROOT / "docs" / "clinical" / "data" / "storage.json"

COLUMNS: tuple[str, ...] = (
    "field",
    "meaning",
    "allowed",
    "source",
    "effective_from",
    "effective_until",
    "status",
    "verification",
    "recheck",
)
DATE_RE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")


def parse_dictionary(text: str) -> tuple[dict[str, dict[str, str]], list[str]]:
    """Rows keyed by lower-cased Field / rule name, plus any parsing problems."""
    problems: list[str] = []
    rows: dict[str, dict[str, str]] = {}
    lines = [line.strip() for line in text.splitlines() if line.strip().startswith("|")]
    for line in lines[1:]:  # lines[0] is the header
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if all(set(cell) <= set("-: ") for cell in cells):
            continue  # the |---|---| separator
        if len(cells) != len(COLUMNS):
            problems.append(f"dictionary line has {len(cells)} cells: {line[:60]}")
            continue
        row = dict(zip(COLUMNS, cells))
        if row["field"].startswith("[") and row["field"].endswith("]"):
            continue  # an unfilled template placeholder
        key = row["field"].lower()
        if key in rows:
            problems.append(f"dictionary has '{row['field']}' more than once")
        rows[key] = row
    return rows, problems


def _same_date(left: str, right: str) -> bool:
    try:
        return dt.date.fromisoformat(left.strip()) == dt.date.fromisoformat(
            right.strip()
        )
    except ValueError:
        return False


def mismatches(dictionary_text: str, data: dict[str, Any]) -> list[str]:
    """Every difference between the copy in ``data`` and the dictionary."""
    rows, problems = parse_dictionary(dictionary_text)
    found = list(problems)

    for record in data["records"]:
        pid = record["product_id"]
        row = rows.get(pid.strip().lower())
        if row is None:
            found.append(f"record '{pid}' has no product entry in the dictionary")
            continue
        if row["status"].lower() != record["entry_status"].strip().lower():
            found.append(f"'{pid}' entry_status differs from the dictionary Status")
        if row["verification"] != record["entry_verification"].strip():
            found.append(
                f"'{pid}' entry_verification differs from the dictionary Verification"
            )
        if not _same_date(row["effective_from"], record["effective_from"]):
            found.append(f"'{pid}' effective_from differs from the dictionary")
        row_until, copy_until = (
            row["effective_until"],
            record["effective_until"].strip(),
        )
        if row_until.lower() == "open" or copy_until.lower() == "open":
            until_matches = row_until.lower() == copy_until.lower()
        else:
            until_matches = row_until == copy_until
        if not until_matches:
            found.append(f"'{pid}' effective_until differs from the dictionary")
        recheck_dates = DATE_RE.findall(row["recheck"])
        if not recheck_dates or not _same_date(
            recheck_dates[-1], record["recheck_date"]
        ):
            found.append(f"'{pid}' recheck_date differs from the dictionary Re-check")

    record_keys: set[str] = set()
    for record in data["records"]:
        record_keys.update(record)
    entries: dict[str, Any] = data["field_entries"]
    for key in sorted(record_keys | set(entries)):
        row = rows.get(key.lower())
        entry = entries.get(key)
        if row is None:
            found.append(f"data key '{key}' has no field entry in the dictionary")
            continue
        if entry is None:
            found.append(f"data key '{key}' has no copy in field_entries")
            continue
        if row["status"].lower() != str(entry.get("status", "")).strip().lower():
            found.append(f"field_entries['{key}'] status differs from the dictionary")
        if row["verification"] != str(entry.get("verification", "")).strip():
            found.append(
                f"field_entries['{key}'] verification differs from the dictionary"
            )
    return found


def _real_inputs() -> tuple[str, dict[str, Any]]:
    return (
        DICTIONARY.read_text(encoding="utf-8"),
        json.loads(DATA_FILE.read_text(encoding="utf-8")),
    )


def test_storage_json_copy_matches_the_data_dictionary() -> None:
    dictionary_text, data = _real_inputs()
    assert mismatches(dictionary_text, data) == []


# The checks below prove the comparison can fail: each alters one copied value.


def test_detects_a_changed_recheck_date() -> None:
    dictionary_text, data = _real_inputs()
    record = data["records"][0]
    later = dt.date.fromisoformat(record["recheck_date"]) + dt.timedelta(days=1)
    record["recheck_date"] = later.isoformat()
    assert any("recheck_date" in m for m in mismatches(dictionary_text, data))


def test_detects_a_changed_product_status_and_verification() -> None:
    dictionary_text, data = _real_inputs()
    changed = copy.deepcopy(data)
    changed["records"][0]["entry_status"] = "Expired"
    changed["records"][0]["entry_verification"] = "UNVERIFIED"
    found = mismatches(dictionary_text, changed)
    assert any("entry_status" in m for m in found)
    assert any("entry_verification" in m for m in found)


def test_detects_changed_effective_dates() -> None:
    dictionary_text, data = _real_inputs()
    record = data["records"][0]
    record["effective_until"] = record["effective_from"]
    earlier = dt.date.fromisoformat(record["effective_from"]) - dt.timedelta(days=1)
    record["effective_from"] = earlier.isoformat()
    found = mismatches(dictionary_text, data)
    assert any("effective_from" in m for m in found)
    assert any("effective_until" in m for m in found)


def test_detects_a_changed_or_missing_field_entry() -> None:
    dictionary_text, data = _real_inputs()
    keys = sorted(data["field_entries"])
    data["field_entries"][keys[0]]["status"] = "Replaced"
    del data["field_entries"][keys[1]]
    found = mismatches(dictionary_text, data)
    assert any(f"field_entries['{keys[0]}'] status" in m for m in found)
    assert any(f"'{keys[1]}' has no copy in field_entries" in m for m in found)


def test_detects_a_record_or_key_missing_from_the_dictionary() -> None:
    dictionary_text, data = _real_inputs()
    pid = data["records"][0]["product_id"]
    key = "brand_name"
    without_rows = "\n".join(
        line
        for line in dictionary_text.splitlines()
        if not line.strip().startswith((f"| {pid} |", f"| {key} |"))
    )
    found = mismatches(without_rows, data)
    assert any(f"record '{pid}' has no product entry" in m for m in found)
    assert any(f"data key '{key}' has no field entry" in m for m in found)
