"""Acceptance tests for docs/specs/eliquis-storage-lookup.md.

Black-box tests written strictly from the approved spec, approved clinical data
file (read-only), and verified golden set. All tests interact with the app only
through the fixtures defined in the spec's Interface contract: `client`,
`fixed_clock`, `start_app`, and `caplog`.
"""

from __future__ import annotations

import copy
import csv
import datetime
import json
import logging
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_FILE = REPO_ROOT / "docs" / "clinical" / "data" / "storage.json"
GOLDEN_SET_FILE = (
    REPO_ROOT / "docs" / "clinical" / "golden_sets" / "eliquis-storage-lookup.csv"
)

DISPLAY_KEYS = (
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

APPROVAL_KEYS = (
    "entry_status",
    "entry_verification",
    "effective_from",
    "effective_until",
    "recheck_date",
)

DATA_KEYS = DISPLAY_KEYS + APPROVAL_KEYS

REQUIRED_TEXT_KEYS = (
    "product_id",
    "brand_name",
    "generic_name",
    "dosage_form",
    "storage_statement",
    "storage_temperature_range",
    "label_url",
    "label_version",
)

NULLABLE_STORAGE_KEYS = (
    "storage_excursion",
    "do_not_freeze",
    "protect_from_light",
    "protect_from_moisture",
)

NOT_FOUND_API_MESSAGE = "No storage information found for this name."
NAME_REQUIRED_OR_EMPTY_MESSAGE = "Enter a brand or generic name."
NAME_TOO_LONG_MESSAGE = "Name is too long (maximum 100 characters)."


def _load_approved_data() -> dict[str, Any]:
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


def _load_eliquis_record() -> dict[str, Any]:
    data = _load_approved_data()
    matches = [r for r in data["records"] if r["product_id"] == "eliquis-tablet"]
    assert len(matches) == 1, (
        "Expected exactly one record with product_id 'eliquis-tablet' in "
        "docs/clinical/data/storage.json."
    )
    return matches[0]


def _load_records_by_id() -> dict[str, dict[str, Any]]:
    data = _load_approved_data()
    return {r["product_id"]: r for r in data["records"]}


def _assert_date_preconditions(record: dict[str, Any]) -> tuple[datetime.date, datetime.date]:
    """Check the spec's two date preconditions before running date-dependent tests."""
    assert record["effective_until"] == "open", (
        "Broken date precondition: record's effective_until must be 'open', "
        f"got {record['effective_until']!r}."
    )
    effective_from = datetime.date.fromisoformat(record["effective_from"])
    recheck_date = datetime.date.fromisoformat(record["recheck_date"])
    assert recheck_date >= effective_from + datetime.timedelta(days=2), (
        "Broken date precondition: record's recheck_date must be at least 2 days "
        f"after effective_from (effective_from={effective_from.isoformat()}, "
        f"recheck_date={recheck_date.isoformat()})."
    )
    return effective_from, recheck_date


def _extract_last_verified(record: dict[str, Any]) -> str:
    prefix = "Approved by Founder "
    verification = record["entry_verification"]
    assert verification.startswith(prefix), (
        f"Expected entry_verification to start with {prefix!r}, got {verification!r}."
    )
    return verification[len(prefix) :]


def _assert_no_stack_trace(body_text: str) -> None:
    assert "Traceback" not in body_text
    assert 'File "' not in body_text


def _assert_version_labels_present(body: dict[str, Any]) -> None:
    for key in ("code_version", "clinical_data_version"):
        assert key in body, f"Missing version field {key!r} in response."
        assert isinstance(body[key], str) and body[key].strip() != "", (
            f"Expected non-empty string for {key!r}, got {body[key]!r}."
        )


def _assert_product_matches_record(
    product: dict[str, Any], record: dict[str, Any]
) -> None:
    for key in DISPLAY_KEYS:
        assert key in product, f"Missing display key {key!r} in product result."
        assert product[key] == record[key], (
            f"Display key {key!r} mismatch: expected {record[key]!r}, got {product[key]!r}."
        )
    for key in APPROVAL_KEYS:
        assert key not in product, (
            f"Approval key {key!r} must not appear at top level of product result."
        )


class _PageParser(HTMLParser):
    """Minimal standard-library HTML parser for black-box page assertions."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._ignored_depth = 0
        self.text_parts: list[str] = []
        self.forms: list[dict[str, Any]] = []
        self._current_form: dict[str, Any] | None = None
        self.links: list[dict[str, Any]] = []
        self._current_link: dict[str, Any] | None = None
        self.tags: list[tuple[str, dict[str, str | None]]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_lower = tag.lower()
        attr_map = {k.lower(): v for k, v in attrs}
        self.tags.append((tag_lower, attr_map))

        if tag_lower in ("script", "style"):
            self._ignored_depth += 1
            return

        if tag_lower == "form":
            self._current_form = {"attrs": attr_map, "inputs": []}
            self.forms.append(self._current_form)
        elif tag_lower == "input" and self._current_form is not None:
            self._current_form["inputs"].append(attr_map)
        elif tag_lower == "a":
            self._current_link = {"href": attr_map.get("href"), "text_parts": []}
            self.links.append(self._current_link)

    def handle_endtag(self, tag: str) -> None:
        tag_lower = tag.lower()
        if tag_lower in ("script", "style") and self._ignored_depth > 0:
            self._ignored_depth -= 1
        elif tag_lower == "form":
            self._current_form = None
        elif tag_lower == "a":
            self._current_link = None

    def handle_data(self, data: str) -> None:
        if self._ignored_depth > 0:
            return
        self.text_parts.append(data)
        if self._current_link is not None:
            self._current_link["text_parts"].append(data)

    @property
    def visible_text(self) -> str:
        return " ".join("".join(self.text_parts).split())


def _parse_html(html_body: str) -> _PageParser:
    parser = _PageParser()
    parser.feed(html_body)
    parser.close()
    return parser


def _assert_value_after_label(visible_text: str, label: str, expected_value: str) -> None:
    assert label in visible_text, f"Expected label {label!r} on page."
    after_label = visible_text.split(label, 1)[1]
    assert expected_value in after_label, (
        f"Expected {expected_value!r} to appear after {label!r}."
    )


def _load_golden_set_params() -> list[Any]:
    rows: list[dict[str, str]] = []
    with GOLDEN_SET_FILE.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            rows.append(row)

    params: list[Any] = []
    for row in rows:
        scenario_id = row["scenario_id"]
        verified_by = (row.get("verified_by") or "").strip()
        if not verified_by:
            params.append(
                pytest.param(
                    row,
                    id=scenario_id,
                    marks=pytest.mark.skip(
                        reason=f"Golden-set row {scenario_id} has empty verified_by."
                    ),
                )
            )
        else:
            params.append(pytest.param(row, id=scenario_id))
    return params


# ---------------------------------------------------------------------------
# Matching (AC-1 through AC-8)
# ---------------------------------------------------------------------------


def test_AC_1_exact_brand_name_match_returns_eliquis_tablet(
    client: Any, fixed_clock: Any
) -> None:
    """AC-1: Given the current date, when `name=ELIQUIS`, then:
    - HTTP 200;
    - `status` is `"found"`;
    - `results` holds exactly one product;
    - `results[0].product_id` is `"eliquis-tablet"`;
    - each of the 12 display keys in `results[0]` equals the record's value
      exactly (JSON `null` stays `null`);
    - none of the 5 approval keys appears in `results[0]` at the top level.
      They appear only through `freshness`.
    """
    record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(record)
    fixed_clock.set(effective_from)

    resp = client.get("/api/storage", params={"name": "ELIQUIS"})
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("application/json")

    body = resp.json()
    assert body["status"] == "found"
    assert body["query"] == "ELIQUIS"
    assert body["message"] is None
    assert body["error"] is None
    _assert_version_labels_present(body)

    assert len(body["results"]) == 1
    product = body["results"][0]
    assert product["product_id"] == "eliquis-tablet"
    _assert_product_matches_record(product, record)
    assert isinstance(product.get("freshness"), dict)


def test_AC_2_generic_name_match_identical_except_query(
    client: Any, fixed_clock: Any
) -> None:
    """AC-2: Given the current date, when `name=apixaban` (the generic name),
    then the response is identical to AC-1's except for `query`. Brand and
    generic names find the same product.
    """
    record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(record)
    fixed_clock.set(effective_from)

    brand_resp = client.get("/api/storage", params={"name": "ELIQUIS"})
    generic_resp = client.get("/api/storage", params={"name": "apixaban"})

    assert brand_resp.status_code == 200
    assert generic_resp.status_code == 200

    brand_body = brand_resp.json()
    generic_body = generic_resp.json()

    assert generic_body["query"] == "apixaban"
    assert {k: v for k, v in generic_body.items() if k != "query"} == {
        k: v for k, v in brand_body.items() if k != "query"
    }


@pytest.mark.parametrize(
    ("raw_input", "expected_query"),
    [
        ("Eliquis", "Eliquis"),
        ("eLiQuIs", "eLiQuIs"),
        ("APIXABAN", "APIXABAN"),
        ("   eliquis   ", "eliquis"),
        ("\tapixaban\n", "apixaban"),
        ("\u00a0ELIQUIS\u00a0", "ELIQUIS"),
    ],
)
def test_AC_3_case_and_surrounding_whitespace_ignored(
    client: Any, fixed_clock: Any, raw_input: str, expected_query: str
) -> None:
    """AC-3: Case and surrounding whitespace are ignored.
    - Each of these inputs gives the AC-1 result (`found`, one product,
      `eliquis-tablet`):
      - `Eliquis`, `eLiQuIs`, `APIXABAN`;
      - `"   eliquis   "`, `"\tapixaban\n"`;
      - `"\u00a0ELIQUIS\u00a0"` (non-breaking spaces).
    - "Whitespace" means any character for which Python's `str.isspace()` is
      true. Only leading and trailing whitespace is removed.
    - Comparison uses Python `str.casefold()` on both sides.
    - `query` in the response equals the input with leading and trailing
      whitespace removed, case unchanged (for example `"eliquis"` for
      `"   eliquis   "`).
    """
    record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(record)
    fixed_clock.set(effective_from)

    baseline = client.get("/api/storage", params={"name": "ELIQUIS"}).json()
    resp = client.get("/api/storage", params={"name": raw_input})

    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "found"
    assert body["query"] == expected_query
    assert body["message"] is None
    assert body["error"] is None
    assert len(body["results"]) == 1
    assert body["results"][0]["product_id"] == "eliquis-tablet"
    assert body["results"] == baseline["results"]


@pytest.mark.parametrize(
    "raw_input",
    [
        "eliq",
        "Eliquiss",
        "apixiban",
        "Eliquis 5 mg",
        "apixaban tablets",
        "Eli quis",
        "ELIQUIS apixaban",
    ],
)
def test_AC_4_partial_misspelled_and_internal_whitespace_not_found(
    client: Any, fixed_clock: Any, raw_input: str
) -> None:
    """AC-4: Only the full name matches.
    - Each of these inputs returns:
      - HTTP 200;
      - `status` `"not_found"`;
      - `results` `[]`;
      - `message` exactly `"No storage information found for this name."`.
    - Inputs: `eliq`, `Eliquiss`, `apixiban`, `Eliquis 5 mg`,
      `apixaban tablets`, `Eli quis`, `ELIQUIS apixaban`.
    - Whitespace inside the name is significant and is never collapsed.
    """
    record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(record)
    fixed_clock.set(effective_from)

    resp = client.get("/api/storage", params={"name": raw_input})
    assert resp.status_code == 200

    body = resp.json()
    assert body["status"] == "not_found"
    assert body["results"] == []
    assert body["message"] == NOT_FOUND_API_MESSAGE
    assert body["error"] is None
    assert body["query"] == raw_input.strip()
    _assert_version_labels_present(body)


@pytest.mark.parametrize(
    "raw_input",
    [
        "warfarin",
        "Wegovy",
        "Rybelsus",
        "ELIQUIS SPRINKLE",
        "<script>alert(1)</script>",
    ],
)
def test_AC_5_unknown_names_not_found(
    client: Any, fixed_clock: Any, raw_input: str
) -> None:
    """AC-5: A name not in the data returns the AC-4 `not_found` response. Each
    of these inputs:
    - `warfarin`, `Wegovy`, `Rybelsus` (amended 2026-12-21; previously
      `Ozempic`, `semaglutide`);
    - `ELIQUIS SPRINKLE` (same label, but not in this app's data);
    - `<script>alert(1)</script>`.
    """
    record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(record)
    fixed_clock.set(effective_from)

    resp = client.get("/api/storage", params={"name": raw_input})
    assert resp.status_code == 200

    body = resp.json()
    assert body["status"] == "not_found"
    assert body["results"] == []
    assert body["message"] == NOT_FOUND_API_MESSAGE
    assert body["error"] is None
    assert body["query"] == raw_input.strip()
    _assert_version_labels_present(body)


@pytest.mark.parametrize("raw_input", ["Éliquis", "ＥＬＩＱＵＩＳ"])
def test_AC_6_no_accent_or_unicode_folding(
    client: Any, fixed_clock: Any, raw_input: str
) -> None:
    """AC-6: There is no accent or Unicode folding. `Éliquis` and `ＥＬＩＱＵＩＳ`
    (full-width letters) each return the AC-4 `not_found` response.
    """
    record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(record)
    fixed_clock.set(effective_from)

    resp = client.get("/api/storage", params={"name": raw_input})
    assert resp.status_code == 200

    body = resp.json()
    assert body["status"] == "not_found"
    assert body["results"] == []
    assert body["message"] == NOT_FOUND_API_MESSAGE
    assert body["error"] is None
    assert body["query"] == raw_input.strip()
    _assert_version_labels_present(body)


@pytest.mark.parametrize(
    ("params", "expected_error", "expected_message"),
    [
        ({}, "name_required", NAME_REQUIRED_OR_EMPTY_MESSAGE),
        ({"name": ""}, "name_empty", NAME_REQUIRED_OR_EMPTY_MESSAGE),
        ({"name": "   "}, "name_empty", NAME_REQUIRED_OR_EMPTY_MESSAGE),
        ({"name": "\t\n"}, "name_empty", NAME_REQUIRED_OR_EMPTY_MESSAGE),
        ({"name": "\u00a0"}, "name_empty", NAME_REQUIRED_OR_EMPTY_MESSAGE),
        ({"name": "a" * 101}, "name_too_long", NAME_TOO_LONG_MESSAGE),
        ({"name": "a" * 1000}, "name_too_long", NAME_TOO_LONG_MESSAGE),
        ({"name": "é" * 101}, "name_too_long", NAME_TOO_LONG_MESSAGE),
    ],
)
def test_AC_7_invalid_input_rejected_safely(
    client: Any,
    fixed_clock: Any,
    params: dict[str, str],
    expected_error: str,
    expected_message: str,
) -> None:
    """AC-7: Invalid input is rejected safely. Each case returns:
    - HTTP 400;
    - `status` `"invalid_input"`;
    - `results` `[]`;
    - `query` `null`;
    - the given `error`:
      - `name` parameter absent -> `"name_required"`;
      - `name=` (empty) -> `"name_empty"`;
      - `name="   "` and `name="\t\n"` -> `"name_empty"`;
      - a name of 101 characters after trimming (for example `"a"` x 101)
        -> `"name_too_long"`;
      - a name of 1,000 characters -> `"name_too_long"`.

    The boundary: a name of exactly 100 characters after trimming (`"a"` x
    100) is accepted and returns HTTP 200 `not_found`. Length is counted in
    Unicode code points (Python `len`) after trimming. No error body contains
    the text `Traceback` or `File "`.
    """
    record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(record)
    fixed_clock.set(effective_from)

    resp = client.get("/api/storage", params=params)
    assert resp.status_code == 400
    _assert_no_stack_trace(resp.text)

    body = resp.json()
    assert body["status"] == "invalid_input"
    assert body["results"] == []
    assert body["query"] is None
    assert body["error"] == expected_error
    assert body["message"] == expected_message
    _assert_version_labels_present(body)


@pytest.mark.parametrize(
    "raw_input",
    [
        "a" * 100,
        f"   {'a' * 100}   ",
        "é" * 100,
    ],
)
def test_AC_7_max_length_boundary_100_code_points_accepted(
    client: Any, fixed_clock: Any, raw_input: str
) -> None:
    """AC-7: The boundary: a name of exactly 100 characters after trimming (`"a"` x
    100) is accepted and returns HTTP 200 `not_found`. Length is counted in
    Unicode code points (Python `len`) after trimming. No error body contains
    the text `Traceback` or `File "`.
    """
    record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(record)
    fixed_clock.set(effective_from)

    resp = client.get("/api/storage", params={"name": raw_input})
    assert resp.status_code == 200

    body = resp.json()
    assert body["status"] == "not_found"
    assert body["results"] == []
    assert body["error"] is None
    assert body["message"] == NOT_FOUND_API_MESSAGE
    assert body["query"] == raw_input.strip()


def test_AC_8_multiple_matching_products_ordered_by_product_id(
    start_app: Any, fixed_clock: Any
) -> None:
    """AC-8: The results list holds every matching product, each once, ordered
    by `product_id` ascending.
    - Test setup: use `start_app` with a data file built from `storage.json`
      by structural changes only (amended 2026-12-21):
      - `records` holds exactly two records: the record, and an exact copy
        of it whose `product_id` is `test-copy-a`. No other record from the
        file is kept.
      - `field_entries` holds only the entries for the 17 data keys, copied
        unchanged from the file. Any other entry in the file is dropped,
        because no record in this test file uses it, and `field_entries` may
        hold only the keys its records use
        (`docs/specs/after-first-use-storage.md`).
    - Then `name=apixaban` returns `found` with exactly two results:
      - their `product_id`s are `["eliquis-tablet", "test-copy-a"]`, in that
        order;
      - each has its own `brand_name`, `generic_name`, and `dosage_form`.
    - This test copies the real record. It invents no new clinical value.
    """
    raw_data = _load_approved_data()
    real_record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(real_record)
    fixed_clock.set(effective_from)

    copied_record = copy.deepcopy(real_record)
    copied_record["product_id"] = "test-copy-a"
    # Place test-copy-a first in the file so ascending sort is genuinely exercised.
    data = {
        "field_entries": {
            key: copy.deepcopy(raw_data["field_entries"][key]) for key in DATA_KEYS
        },
        "records": [copied_record, copy.deepcopy(real_record)],
    }

    started = start_app(data_text=json.dumps(data))
    assert started.started is True
    assert started.client is not None
    assert started.error_code is None

    resp = started.client.get("/api/storage", params={"name": "apixaban"})
    assert resp.status_code == 200

    body = resp.json()
    assert body["status"] == "found"
    assert [item["product_id"] for item in body["results"]] == [
        "eliquis-tablet",
        "test-copy-a",
    ]
    for item in body["results"]:
        assert item["brand_name"] == real_record["brand_name"]
        assert item["generic_name"] == real_record["generic_name"]
        assert item["dosage_form"] == real_record["dosage_form"]


# ---------------------------------------------------------------------------
# What each answer shows (AC-9 and AC-10)
# ---------------------------------------------------------------------------


def test_AC_9_json_shows_exact_unopened_storage_fields(
    client: Any, fixed_clock: Any
) -> None:
    """AC-9: The answer shows only unopened-product storage, exactly as the
    data file holds it.
    - In AC-1's response, `storage_statement`, `storage_temperature_range`,
      `storage_excursion`, `do_not_freeze`, `protect_from_light`, and
      `protect_from_moisture` equal the record's values (strings or `null`).
    """
    record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(record)
    fixed_clock.set(effective_from)

    resp = client.get("/api/storage", params={"name": "ELIQUIS"})
    assert resp.status_code == 200
    product = resp.json()["results"][0]

    for key in (
        "storage_statement",
        "storage_temperature_range",
        "storage_excursion",
        "do_not_freeze",
        "protect_from_light",
        "protect_from_moisture",
    ):
        assert product[key] == record[key]


def test_AC_9_page_shows_unopened_storage_labels_and_omits_nulls(
    client: Any, fixed_clock: Any
) -> None:
    """AC-9: On the page (`GET /?name=Eliquis`, current date), the result shows:
    - the brand name, generic name, and dosage form;
    - the full storage statement after the label `Storage statement:`;
    - the temperature range after `Temperature:`;
    - and, only when its value is not `null`, each of these labels with
      its value: `Excursions:`, `Freezing:`, `Light:`, `Moisture:`.
    - When a value is `null`, its label does not appear anywhere in the
      result.
    """
    record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(record)
    fixed_clock.set(effective_from)

    resp = client.get("/", params={"name": "Eliquis"})
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/html")

    parsed = _parse_html(resp.text)
    visible = parsed.visible_text

    assert record["brand_name"] in visible
    assert record["generic_name"] in visible
    assert record["dosage_form"] in visible

    _assert_value_after_label(visible, "Storage statement:", record["storage_statement"])
    _assert_value_after_label(visible, "Temperature:", record["storage_temperature_range"])

    optional_labels = (
        ("storage_excursion", "Excursions:"),
        ("do_not_freeze", "Freezing:"),
        ("protect_from_light", "Light:"),
        ("protect_from_moisture", "Moisture:"),
    )
    for key, label in optional_labels:
        value = record[key]
        if value is not None:
            _assert_value_after_label(visible, label, value)
        else:
            assert label not in visible, (
                f"Label {label!r} must not appear when {key!r} is null."
            )


def test_AC_10_source_link_and_version_shown_in_json_and_page(
    client: Any, fixed_clock: Any
) -> None:
    """AC-10: Every answer shows its source.
    - JSON: `results[0].label_url` and `results[0].label_version` equal the
      record's values.
    - Page: the result contains a link (`<a>` element) whose `href` equals
      `label_url`, and the text of `label_version`, under the label
      `Source:`.
    """
    record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(record)
    fixed_clock.set(effective_from)

    api_resp = client.get("/api/storage", params={"name": "ELIQUIS"})
    assert api_resp.status_code == 200
    product = api_resp.json()["results"][0]
    assert product["label_url"] == record["label_url"]
    assert product["label_version"] == record["label_version"]

    page_resp = client.get("/", params={"name": "Eliquis"})
    assert page_resp.status_code == 200
    parsed = _parse_html(page_resp.text)

    hrefs = [link["href"] for link in parsed.links]
    assert record["label_url"] in hrefs, (
        f"Expected an <a> element with href={record['label_url']!r}."
    )
    _assert_value_after_label(parsed.visible_text, "Source:", record["label_version"])


# ---------------------------------------------------------------------------
# Freshness (AC-11 through AC-13)
# ---------------------------------------------------------------------------


def test_AC_11_current_date_freshness_status_and_no_warning(
    client: Any, fixed_clock: Any
) -> None:
    """AC-11: On the current date, `results[0].freshness` is:
    - `status` `"current"`;
    - `reasons` `[]`;
    - `warning` `null`;
    - `last_verified` the date in the record's `entry_verification`
      (`Approved by Founder YYYY-MM-DD`);
    - `recheck_due` the record's `recheck_date`;
    - `effective_from` and `effective_until` the record's values
      (`effective_until` is the string `"open"`).

    The page shows no text `Not re-verified since`.
    """
    record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(record)
    last_verified = _extract_last_verified(record)
    fixed_clock.set(effective_from)

    api_resp = client.get("/api/storage", params={"name": "ELIQUIS"})
    assert api_resp.status_code == 200
    freshness = api_resp.json()["results"][0]["freshness"]

    assert freshness == {
        "status": "current",
        "reasons": [],
        "warning": None,
        "last_verified": last_verified,
        "recheck_due": record["recheck_date"],
        "effective_from": record["effective_from"],
        "effective_until": record["effective_until"],
    }

    page_resp = client.get("/", params={"name": "Eliquis"})
    assert page_resp.status_code == 200
    visible = _parse_html(page_resp.text).visible_text
    assert "Not re-verified since" not in visible
    _assert_value_after_label(visible, "Last verified:", last_verified)


def test_AC_12_past_recheck_date_warns_without_withholding(
    client: Any, fixed_clock: Any
) -> None:
    """AC-12: Re-check date passed. With `fixed_clock` set to the record's
    `recheck_date` plus 1 day:
    - `freshness.status` is `"not_reverified"`;
    - `reasons` is `["past_recheck_date"]`;
    - `warning` is exactly `"Not re-verified since <last_verified>."` (the
      date from AC-11);
    - all 12 display keys are still returned with the record's values (not
      withheld);
    - the page shows the same warning text inside that product's result.
    """
    record = _load_eliquis_record()
    _, recheck_date = _assert_date_preconditions(record)
    last_verified = _extract_last_verified(record)
    expected_warning = f"Not re-verified since {last_verified}."

    fixed_clock.set(recheck_date + datetime.timedelta(days=1))

    api_resp = client.get("/api/storage", params={"name": "ELIQUIS"})
    assert api_resp.status_code == 200
    product = api_resp.json()["results"][0]
    _assert_product_matches_record(product, record)

    freshness = product["freshness"]
    assert freshness["status"] == "not_reverified"
    assert freshness["reasons"] == ["past_recheck_date"]
    assert freshness["warning"] == expected_warning
    assert freshness["last_verified"] == last_verified

    page_resp = client.get("/", params={"name": "Eliquis"})
    assert page_resp.status_code == 200
    visible = _parse_html(page_resp.text).visible_text
    assert expected_warning in visible
    assert record["storage_statement"] in visible


def test_AC_12_on_recheck_date_boundary_is_current(
    client: Any, fixed_clock: Any
) -> None:
    """AC-12: Boundary: with the clock set on `recheck_date`, `status` is
    `"current"`.
    """
    record = _load_eliquis_record()
    _, recheck_date = _assert_date_preconditions(record)
    fixed_clock.set(recheck_date)

    api_resp = client.get("/api/storage", params={"name": "ELIQUIS"})
    assert api_resp.status_code == 200
    freshness = api_resp.json()["results"][0]["freshness"]
    assert freshness["status"] == "current"
    assert freshness["reasons"] == []
    assert freshness["warning"] is None

    page_resp = client.get("/", params={"name": "Eliquis"})
    assert page_resp.status_code == 200
    assert "Not re-verified since" not in _parse_html(page_resp.text).visible_text


def test_AC_13_before_effective_from_warns_without_withholding(
    client: Any, fixed_clock: Any
) -> None:
    """AC-13: Outside the effective dates, and combined reasons.
    - Before the start date. With `fixed_clock` set to `effective_from`
      minus 1 day:
      - `freshness.status` is `"not_reverified"`;
      - `reasons` is `["before_effective_from"]`;
      - `warning` is the AC-12 text;
      - all 12 display keys are still returned.
    """
    record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(record)
    last_verified = _extract_last_verified(record)
    expected_warning = f"Not re-verified since {last_verified}."

    fixed_clock.set(effective_from - datetime.timedelta(days=1))

    api_resp = client.get("/api/storage", params={"name": "ELIQUIS"})
    assert api_resp.status_code == 200
    product = api_resp.json()["results"][0]
    _assert_product_matches_record(product, record)

    freshness = product["freshness"]
    assert freshness["status"] == "not_reverified"
    assert freshness["reasons"] == ["before_effective_from"]
    assert freshness["warning"] == expected_warning

    page_resp = client.get("/", params={"name": "Eliquis"})
    assert page_resp.status_code == 200
    assert expected_warning in _parse_html(page_resp.text).visible_text


def test_AC_13_effective_until_boundary_and_after_effective_until(
    start_app: Any, fixed_clock: Any
) -> None:
    """AC-13: After the end date. Setup: use `start_app` with a data file whose
    record has `effective_until` changed from `open` to the record's own
    `effective_from` date (call it D). Only `storage.json` is edited.
    Nothing else changes.
    - Clock D -> `status` `"current"`, `reasons` `[]`.
    - Clock D + 1 day -> `status` `"not_reverified"`, `reasons` exactly
      `["after_effective_until"]`. By the date preconditions, D + 1 day is
      on or before `recheck_date`, so `past_recheck_date` does not apply.
    """
    data = _load_approved_data()
    record = next(r for r in data["records"] if r["product_id"] == "eliquis-tablet")
    effective_from, _ = _assert_date_preconditions(record)
    last_verified = _extract_last_verified(record)
    expected_warning = f"Not re-verified since {last_verified}."

    record["effective_until"] = effective_from.isoformat()

    started = start_app(data_text=json.dumps(data))
    assert started.started is True
    assert started.client is not None
    assert started.error_code is None

    # On D: current
    fixed_clock.set(effective_from)
    on_d = started.client.get("/api/storage", params={"name": "ELIQUIS"})
    assert on_d.status_code == 200
    on_d_freshness = on_d.json()["results"][0]["freshness"]
    assert on_d_freshness["status"] == "current"
    assert on_d_freshness["reasons"] == []
    assert on_d_freshness["warning"] is None
    assert on_d_freshness["effective_until"] == effective_from.isoformat()

    # On D + 1 day: after_effective_until only
    fixed_clock.set(effective_from + datetime.timedelta(days=1))
    after_d = started.client.get("/api/storage", params={"name": "ELIQUIS"})
    assert after_d.status_code == 200
    product = after_d.json()["results"][0]
    _assert_product_matches_record(product, record)
    assert product["freshness"]["status"] == "not_reverified"
    assert product["freshness"]["reasons"] == ["after_effective_until"]
    assert product["freshness"]["warning"] == expected_warning


def test_AC_13_combined_reasons_in_fixed_order(
    start_app: Any, fixed_clock: Any
) -> None:
    """AC-13: Combined reasons, with the same modified data file
    (`effective_until` = D): clock set to `recheck_date` plus 1 day -> `reasons`
    is exactly `["after_effective_until", "past_recheck_date"]`, in that order.

    The fixed order of reasons is: `before_effective_from`,
    `after_effective_until`, `past_recheck_date`.
    """
    data = _load_approved_data()
    record = next(r for r in data["records"] if r["product_id"] == "eliquis-tablet")
    effective_from, recheck_date = _assert_date_preconditions(record)
    last_verified = _extract_last_verified(record)
    expected_warning = f"Not re-verified since {last_verified}."

    record["effective_until"] = effective_from.isoformat()

    started = start_app(data_text=json.dumps(data))
    assert started.started is True
    assert started.client is not None

    fixed_clock.set(recheck_date + datetime.timedelta(days=1))
    resp = started.client.get("/api/storage", params={"name": "ELIQUIS"})
    assert resp.status_code == 200
    product = resp.json()["results"][0]
    _assert_product_matches_record(product, record)

    assert product["freshness"]["status"] == "not_reverified"
    assert product["freshness"]["reasons"] == [
        "after_effective_until",
        "past_recheck_date",
    ]
    assert product["freshness"]["warning"] == expected_warning


# ---------------------------------------------------------------------------
# Not found and the page (AC-14 and AC-15)
# ---------------------------------------------------------------------------


def test_AC_14_landing_page_has_search_form_and_no_results(
    client: Any, fixed_clock: Any
) -> None:
    """AC-14: The page and its not-found message.
    - `GET /` with no `name` parameter returns HTTP 200 with
      `Content-Type: text/html`. The page holds a search form:
      - a `<form>` with `method="get"` and `action="/"`;
      - containing an `<input>` with `name="name"`.

      It shows no results and no not-found message.
    """
    record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(record)
    fixed_clock.set(effective_from)

    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/html")

    parsed = _parse_html(resp.text)
    matching_forms = [
        form
        for form in parsed.forms
        if (form["attrs"].get("method") or "").lower() == "get"
        and form["attrs"].get("action") == "/"
        and any(inp.get("name") == "name" for inp in form["inputs"])
    ]
    assert len(matching_forms) >= 1, (
        "Expected a <form method='get' action='/'> containing <input name='name'>."
    )

    visible = parsed.visible_text
    assert "Storage statement:" not in visible
    assert "No storage information found" not in visible


def test_AC_14_page_not_found_message(client: Any, fixed_clock: Any) -> None:
    """AC-14: `GET /?name=warfarin` returns HTTP 200, and the page contains the
    text `No storage information found for "warfarin".`
    """
    record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(record)
    fixed_clock.set(effective_from)

    resp = client.get("/", params={"name": "warfarin"})
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/html")

    parsed = _parse_html(resp.text)
    assert 'No storage information found for "warfarin".' in parsed.visible_text


def test_AC_15_page_escapes_html_and_script_input(
    client: Any, fixed_clock: Any
) -> None:
    """AC-15: The page never reflects raw HTML.
    - For `name=<script>alert(1)</script>`:
      - the response body does not contain `<script>alert(1)</script>`;
      - it does contain `&lt;script&gt;alert(1)&lt;/script&gt;`.
    - For `name="><img src=x onerror=alert(1)>`, the body does not contain
      `<img src=x onerror=alert(1)>`.
    """
    record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(record)
    fixed_clock.set(effective_from)

    script_resp = client.get("/", params={"name": "<script>alert(1)</script>"})
    assert script_resp.status_code == 200
    assert "<script>alert(1)</script>" not in script_resp.text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in script_resp.text

    img_payload = '"><img src=x onerror=alert(1)>'
    img_resp = client.get("/", params={"name": img_payload})
    assert img_resp.status_code == 200
    assert "<img src=x onerror=alert(1)>" not in img_resp.text
    parsed_img = _parse_html(img_resp.text)
    assert not any(
        tag == "img" and "onerror" in attrs for tag, attrs in parsed_img.tags
    )


@pytest.mark.parametrize(
    ("raw_input", "expected_message"),
    [
        ("", NAME_REQUIRED_OR_EMPTY_MESSAGE),
        ("   ", NAME_REQUIRED_OR_EMPTY_MESSAGE),
        ("a" * 101, NAME_TOO_LONG_MESSAGE),
    ],
)
def test_AC_15_page_rejects_invalid_input_safely(
    client: Any, fixed_clock: Any, raw_input: str, expected_message: str
) -> None:
    """AC-15: Invalid input on the page:
    - `GET /?name=` (empty) returns HTTP 400 with
      `Enter a brand or generic name.`;
    - 101 characters returns HTTP 400 with
      `Name is too long (maximum 100 characters).`;
    - neither contains `Traceback`.
    """
    record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(record)
    fixed_clock.set(effective_from)

    resp = client.get("/", params={"name": raw_input})
    assert resp.status_code == 400
    assert resp.headers["content-type"].startswith("text/html")
    _assert_no_stack_trace(resp.text)
    assert expected_message in _parse_html(resp.text).visible_text


# ---------------------------------------------------------------------------
# Traceability (AC-16 and AC-17)
# ---------------------------------------------------------------------------


def test_AC_16_custom_version_labels_on_all_api_and_page_responses(
    start_app: Any, fixed_clock: Any
) -> None:
    """AC-16: Version labels on every answer.
    - With `start_app(code_version="abc1234", clinical_data_version="def5678")`,
      every `/api/storage` response (found, not found, invalid input) has
      `code_version` `"abc1234"` and `clinical_data_version` `"def5678"`.
    - The found page and the not-found page each show both values, after the
      labels `Code version:` and `Clinical-data version:`.
    """
    record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(record)
    fixed_clock.set(effective_from)

    started = start_app(code_version="abc1234", clinical_data_version="def5678")
    assert started.started is True
    assert started.client is not None

    api_cases = (
        {"name": "ELIQUIS"},
        {"name": "warfarin"},
        {"name": ""},
        {},
        {"name": "a" * 101},
    )
    for params in api_cases:
        resp = started.client.get("/api/storage", params=params)
        body = resp.json()
        assert body["code_version"] == "abc1234"
        assert body["clinical_data_version"] == "def5678"

    for page_params in ({"name": "Eliquis"}, {"name": "warfarin"}, {"name": ""}):
        page_resp = started.client.get("/", params=page_params)
        visible = _parse_html(page_resp.text).visible_text
        _assert_value_after_label(visible, "Code version:", "abc1234")
        _assert_value_after_label(visible, "Clinical-data version:", "def5678")


def test_AC_16_default_client_returns_non_empty_version_labels(
    client: Any, fixed_clock: Any
) -> None:
    """AC-16: With `client`, both fields are present and non-empty on every
    `/api/storage` response.
    """
    record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(record)
    fixed_clock.set(effective_from)

    for params in ({"name": "ELIQUIS"}, {"name": "warfarin"}, {"name": ""}):
        body = client.get("/api/storage", params=params).json()
        _assert_version_labels_present(body)


def test_AC_17_api_and_page_lookups_write_structured_log_entry(
    start_app: Any, fixed_clock: Any, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-17: One log entry per lookup, with versions and without the search
    term.
    - Each `GET /api/storage` request, and each `GET /` request that has a
      `name` parameter, writes exactly one log record:
      - logger named `storage_lookup`, level INFO;
      - the message is a JSON object with these keys:
        - `event`: always `"storage_lookup"`;
        - `route`: `"api"` or `"page"`;
        - `outcome`: `"found"`, `"not_found"`, or `"invalid_input"`;
        - `product_ids`: a list of strings;
        - `not_reverified_product_ids`: a list of strings;
        - `code_version`;
        - `clinical_data_version`.
    - `outcome`, `product_ids`, and both version values match the response.
    """
    record = _load_eliquis_record()
    effective_from, recheck_date = _assert_date_preconditions(record)

    started = start_app(code_version="abc1234", clinical_data_version="def5678")
    assert started.started is True
    assert started.client is not None

    cases = [
        (
            effective_from,
            "/api/storage",
            {"name": "ELIQUIS"},
            "api",
            "found",
            ["eliquis-tablet"],
            [],
        ),
        (
            recheck_date + datetime.timedelta(days=1),
            "/api/storage",
            {"name": "ELIQUIS"},
            "api",
            "found",
            ["eliquis-tablet"],
            ["eliquis-tablet"],
        ),
        (
            effective_from,
            "/api/storage",
            {"name": "warfarin"},
            "api",
            "not_found",
            [],
            [],
        ),
        (
            effective_from,
            "/api/storage",
            {"name": ""},
            "api",
            "invalid_input",
            [],
            [],
        ),
        (
            effective_from,
            "/api/storage",
            {},
            "api",
            "invalid_input",
            [],
            [],
        ),
        (
            effective_from,
            "/",
            {"name": "Eliquis"},
            "page",
            "found",
            ["eliquis-tablet"],
            [],
        ),
        (
            recheck_date + datetime.timedelta(days=1),
            "/",
            {"name": "Eliquis"},
            "page",
            "found",
            ["eliquis-tablet"],
            ["eliquis-tablet"],
        ),
        (
            effective_from,
            "/",
            {"name": "warfarin"},
            "page",
            "not_found",
            [],
            [],
        ),
        (
            effective_from,
            "/",
            {"name": ""},
            "page",
            "invalid_input",
            [],
            [],
        ),
    ]

    for (
        clock_date,
        path,
        params,
        expected_route,
        expected_outcome,
        expected_ids,
        expected_not_reverified_ids,
    ) in cases:
        fixed_clock.set(clock_date)
        with caplog.at_level(logging.INFO, logger="storage_lookup"):
            caplog.clear()
            resp = started.client.get(path, params=params)

        lookup_records = [
            rec for rec in caplog.records if rec.name == "storage_lookup"
        ]
        assert len(lookup_records) == 1, (
            f"Expected exactly 1 storage_lookup log record for {path} {params}, "
            f"got {len(lookup_records)}."
        )
        log_record = lookup_records[0]
        assert log_record.levelno == logging.INFO

        payload = json.loads(log_record.getMessage())
        assert payload["event"] == "storage_lookup"
        assert payload["route"] == expected_route
        assert payload["outcome"] == expected_outcome
        assert payload["product_ids"] == expected_ids
        assert payload["not_reverified_product_ids"] == expected_not_reverified_ids
        assert payload["code_version"] == "abc1234"
        assert payload["clinical_data_version"] == "def5678"

        if expected_route == "api":
            body = resp.json()
            assert payload["outcome"] == body["status"]
            assert payload["product_ids"] == [r["product_id"] for r in body["results"]]
            assert payload["code_version"] == body["code_version"]
            assert payload["clinical_data_version"] == body["clinical_data_version"]


def test_AC_17_search_term_never_logged(
    client: Any, fixed_clock: Any, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-17: The search term is never logged. After a request with
    `name=zz-unique-term-7Q`, that string appears in no log record.
    """
    record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(record)
    fixed_clock.set(effective_from)

    sentinel = "zz-unique-term-7Q"
    with caplog.at_level(logging.DEBUG):
        caplog.clear()
        client.get("/api/storage", params={"name": sentinel})
        client.get("/", params={"name": sentinel})
        client.get("/api/storage", params={"name": sentinel + ("x" * 100)})
        client.get("/", params={"name": sentinel + ("x" * 100)})

    for rec in caplog.records:
        assert sentinel not in rec.getMessage()


def test_AC_17_landing_page_without_name_writes_no_lookup_log(
    client: Any, fixed_clock: Any, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-17: `GET /` without `name` writes no `storage_lookup` record."""
    record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(record)
    fixed_clock.set(effective_from)

    with caplog.at_level(logging.INFO, logger="storage_lookup"):
        caplog.clear()
        resp = client.get("/")

    assert resp.status_code == 200
    lookup_records = [rec for rec in caplog.records if rec.name == "storage_lookup"]
    assert lookup_records == []


# ---------------------------------------------------------------------------
# Start-up fail-closed checks (AC-18)
# ---------------------------------------------------------------------------


def test_AC_18_valid_approved_data_and_version_labels_starts(start_app: Any) -> None:
    """AC-18: With the unmodified approved data file and both labels set,
    `started` is `True`.
    """
    res_default = start_app()
    assert res_default.started is True
    assert res_default.client is not None
    assert res_default.error_code is None

    max_len_label = "Ab09._-" + ("a" * 57)  # 64 characters
    res_boundary = start_app(
        code_version=max_len_label, clinical_data_version=max_len_label
    )
    assert res_boundary.started is True
    assert res_boundary.client is not None
    assert res_boundary.error_code is None


@pytest.mark.parametrize(
    "kwargs",
    [
        {"code_version": None},
        {"code_version": ""},
        {"code_version": "   "},
        {"code_version": "abc def"},
        {"code_version": "abc/123"},
        {"code_version": "a" * 65},
        {"clinical_data_version": None},
        {"clinical_data_version": ""},
        {"clinical_data_version": "   "},
        {"clinical_data_version": "def/567"},
        {"clinical_data_version": "b" * 65},
    ],
)
def test_AC_18_missing_or_malformed_version_labels_refuse_start(
    start_app: Any, kwargs: dict[str, Any]
) -> None:
    """AC-18: 1. Version labels:
    - `code_version` missing, empty, or malformed -> `version_label_missing`;
    - `clinical_data_version` missing, empty, or malformed ->
      `version_label_missing`.
    """
    res = start_app(**kwargs)
    assert res.started is False
    assert res.client is None
    assert res.error_code == "version_label_missing"


def test_AC_18_missing_data_file_refuses_start(start_app: Any) -> None:
    """AC-18: 2. Data file:
    - data file absent -> `data_file_missing`.
    """
    res = start_app(data_file_present=False)
    assert res.started is False
    assert res.client is None
    assert res.error_code == "data_file_missing"


def _build_invalid_data_file_cases() -> list[Any]:
    """Generate structural mutations of the real approved data file for AC-18."""
    base = _load_approved_data()
    cases: list[Any] = []

    def add_case(case_id: str, mutator: Any) -> None:
        cloned = copy.deepcopy(base)
        mutated = mutator(cloned)
        text = mutated if isinstance(mutated, str) else json.dumps(mutated)
        cases.append(pytest.param(text, id=case_id))

    # JSON & top-level shape
    add_case("invalid_json", lambda _: "{not valid json")
    add_case("top_level_not_object", lambda _: [])
    add_case("missing_field_entries", lambda d: {"records": d["records"]})
    add_case("missing_records", lambda d: {"field_entries": d["field_entries"]})
    add_case("extra_top_level_key", lambda d: {**d, "extra": True})
    add_case("empty_records", lambda d: {**d, "records": []})
    add_case("records_not_list", lambda d: {**d, "records": {}})

    # Record missing each of the 17 data keys
    for key in DATA_KEYS:
        add_case(
            f"record_missing_{key}",
            lambda d, k=key: (d["records"][0].pop(k), d)[1],
        )

    # Extra key on record
    add_case(
        "record_extra_key",
        lambda d: (d["records"][0].__setitem__("extra_key", "value"), d)[1],
    )

    # Required text fields: empty, non-string, leading/trailing whitespace
    for key in REQUIRED_TEXT_KEYS:
        add_case(
            f"required_{key}_empty",
            lambda d, k=key: (d["records"][0].__setitem__(k, ""), d)[1],
        )
        add_case(
            f"required_{key}_not_string",
            lambda d, k=key: (d["records"][0].__setitem__(k, 123), d)[1],
        )
        add_case(
            f"required_{key}_leading_space",
            lambda d, k=key: (
                d["records"][0].__setitem__(k, " " + d["records"][0][k]),
                d,
            )[1],
        )
        add_case(
            f"required_{key}_trailing_space",
            lambda d, k=key: (
                d["records"][0].__setitem__(k, d["records"][0][k] + " "),
                d,
            )[1],
        )

    # Nullable storage fields: empty string or non-string
    for key in NULLABLE_STORAGE_KEYS:
        add_case(
            f"nullable_{key}_empty_string",
            lambda d, k=key: (d["records"][0].__setitem__(k, ""), d)[1],
        )
        add_case(
            f"nullable_{key}_not_string",
            lambda d, k=key: (d["records"][0].__setitem__(k, 42), d)[1],
        )

    # Storage components must appear verbatim inside storage_statement
    for key in (
        "storage_temperature_range",
        "storage_excursion",
        "do_not_freeze",
        "protect_from_light",
        "protect_from_moisture",
    ):
        add_case(
            f"component_{key}_not_in_statement",
            lambda d, k=key: (
                d["records"][0].__setitem__(
                    k, d["records"][0]["storage_temperature_range"] + "X"
                ),
                d,
            )[1],
        )

    # label_url must start with https://
    add_case(
        "label_url_not_https",
        lambda d: (
            d["records"][0].__setitem__(
                "label_url",
                d["records"][0]["label_url"].replace("https://", "http://", 1),
            ),
            d,
        )[1],
    )

    # Duplicate product_id
    add_case(
        "duplicate_product_id",
        lambda d: (d["records"].append(copy.deepcopy(d["records"][0])), d)[1],
    )

    # Malformed approval keys on record
    add_case(
        "entry_status_malformed",
        lambda d: (d["records"][0].__setitem__("entry_status", "Pending"), d)[1],
    )
    add_case(
        "entry_verification_malformed",
        lambda d: (
            d["records"][0].__setitem__("entry_verification", "Approved 2026-12-20"),
            d,
        )[1],
    )
    add_case(
        "entry_verification_invalid_date",
        lambda d: (
            d["records"][0].__setitem__(
                "entry_verification", "Approved by Founder 2026-02-30"
            ),
            d,
        )[1],
    )
    add_case(
        "effective_from_malformed",
        lambda d: (d["records"][0].__setitem__("effective_from", "2026/08/17"), d)[1],
    )
    add_case(
        "recheck_date_malformed",
        lambda d: (d["records"][0].__setitem__("recheck_date", "open"), d)[1],
    )
    add_case(
        "effective_until_malformed",
        lambda d: (d["records"][0].__setitem__("effective_until", "never"), d)[1],
    )

    def _set_effective_until_before_from(d: dict[str, Any]) -> dict[str, Any]:
        eff_from = datetime.date.fromisoformat(d["records"][0]["effective_from"])
        d["records"][0]["effective_until"] = (
            eff_from - datetime.timedelta(days=1)
        ).isoformat()
        return d

    add_case("effective_until_before_effective_from", _set_effective_until_before_from)

    # Malformed field_entries
    add_case(
        "field_entries_missing_key",
        lambda d: (d["field_entries"].pop("brand_name"), d)[1],
    )
    add_case(
        "field_entries_extra_key",
        lambda d: (
            d["field_entries"].__setitem__(
                "unexpected_key",
                {"status": "Approved", "verification": d["records"][0]["entry_verification"]},
            ),
            d,
        )[1],
    )
    add_case(
        "field_entries_value_not_object",
        lambda d: (d["field_entries"].__setitem__("brand_name", "Approved"), d)[1],
    )
    add_case(
        "field_entries_missing_verification",
        lambda d: (d["field_entries"]["brand_name"].pop("verification"), d)[1],
    )
    add_case(
        "field_entries_extra_subkey",
        lambda d: (d["field_entries"]["brand_name"].__setitem__("extra", "x"), d)[1],
    )
    add_case(
        "field_entries_malformed_status",
        lambda d: (
            d["field_entries"]["brand_name"].__setitem__("status", "Pending"),
            d,
        )[1],
    )
    add_case(
        "field_entries_malformed_verification",
        lambda d: (
            d["field_entries"]["brand_name"].__setitem__(
                "verification", "Approved 2026-12-20"
            ),
            d,
        )[1],
    )

    return cases


@pytest.mark.parametrize("mutated_data_text", _build_invalid_data_file_cases())
def test_AC_18_invalid_data_file_structure_and_fields_refuse_start(
    start_app: Any, mutated_data_text: str
) -> None:
    """AC-18: 2. Data file:
    each invalid JSON, schema, field type/whitespace, excerpt-in-statement,
    https URL, duplicate product_id, malformed approval key, or malformed
    field_entries case -> `data_file_invalid`.
    """
    res = start_app(data_text=mutated_data_text)
    assert res.started is False
    assert res.client is None
    assert res.error_code == "data_file_invalid"


def _build_unapproved_cases() -> list[Any]:
    base = _load_approved_data()
    cases: list[Any] = []

    def add_case(case_id: str, mutator: Any) -> None:
        cloned = copy.deepcopy(base)
        mutator(cloned)
        cases.append(pytest.param(json.dumps(cloned), id=case_id))

    for status in ("Draft", "Expired", "Replaced"):
        add_case(
            f"record_status_{status}",
            lambda d, s=status: d["records"][0].__setitem__("entry_status", s),
        )

    add_case(
        "record_verification_unverified",
        lambda d: d["records"][0].__setitem__("entry_verification", "UNVERIFIED"),
    )

    for status in ("Draft", "Expired", "Replaced"):
        add_case(
            f"field_entry_storage_excursion_{status}",
            lambda d, s=status: d["field_entries"]["storage_excursion"].__setitem__(
                "status", s
            ),
        )

    add_case(
        "field_entry_brand_name_unverified",
        lambda d: d["field_entries"]["brand_name"].__setitem__(
            "verification", "UNVERIFIED"
        ),
    )

    return cases


@pytest.mark.parametrize("unapproved_data_text", _build_unapproved_cases())
def test_AC_18_unapproved_record_or_field_entry_refuses_start(
    start_app: Any, unapproved_data_text: str
) -> None:
    """AC-18: 3. Approval (from the copy in `storage.json` only), each ->
    `entry_not_approved`:
    - a record's `entry_status` is not `Approved` (for example `Draft`,
      `Expired`, or `Replaced`);
    - a record's `entry_verification` is not
      `Approved by Founder YYYY-MM-DD`;
    - any `field_entries` value is not `Approved` with
      `Approved by Founder YYYY-MM-DD` (for example, `storage_excursion`
      set to `Expired`).
    """
    res = start_app(data_text=unapproved_data_text)
    assert res.started is False
    assert res.client is None
    assert res.error_code == "entry_not_approved"


def test_AC_18_startup_check_precedence_order(start_app: Any) -> None:
    """AC-18: The app runs its checks in the order below, and the first failing
    group decides the code:
    1. Version labels (`version_label_missing`)
    2. Data file (`data_file_missing`, `data_file_invalid`)
    3. Approval (`entry_not_approved`)
    """
    # Group 1 (version label missing) beats Group 2 (data file missing).
    res_1_vs_2 = start_app(code_version=None, data_file_present=False)
    assert res_1_vs_2.started is False
    assert res_1_vs_2.client is None
    assert res_1_vs_2.error_code == "version_label_missing"

    # Group 2 (data file invalid) beats Group 3 (entry not approved).
    data = _load_approved_data()
    data["records"][0]["entry_status"] = "Draft"
    data["records"][0]["label_url"] = data["records"][0]["label_url"].replace(
        "https://", "http://", 1
    )
    res_2_vs_3 = start_app(data_text=json.dumps(data))
    assert res_2_vs_3.started is False
    assert res_2_vs_3.client is None
    assert res_2_vs_3.error_code == "data_file_invalid"


# ---------------------------------------------------------------------------
# Verification expectations (VE-1 through VE-6)
# ---------------------------------------------------------------------------


def test_VE_1_unapproved_entry_never_served(start_app: Any) -> None:
    """VE-1: An unapproved entry is never served. Covered by the approval group
    in AC-18. In addition, at least one test shows that after an approval
    failure, no request can return a storage value (`client` is `None`).
    """
    data = _load_approved_data()
    data["records"][0]["entry_status"] = "Draft"
    res = start_app(data_text=json.dumps(data))
    assert res.started is False
    assert res.error_code == "entry_not_approved"
    assert res.client is None


def test_VE_2_values_come_from_data_file_not_code(
    start_app: Any, fixed_clock: Any
) -> None:
    """VE-2: Values come from the data file, not from code. With `start_app`,
    replace the record's `storage_temperature_range` with another exact
    excerpt of its own `storage_statement` (for example `20°C to 25°C`).
    `name=ELIQUIS` must then return that new excerpt.
    """
    data = _load_approved_data()
    record = next(r for r in data["records"] if r["product_id"] == "eliquis-tablet")
    effective_from, _ = _assert_date_preconditions(record)
    fixed_clock.set(effective_from)

    original_range = record["storage_temperature_range"]
    alt_excerpt = original_range.split(" (")[0].strip()
    assert alt_excerpt != ""
    assert alt_excerpt != original_range
    assert alt_excerpt in record["storage_statement"]

    record["storage_temperature_range"] = alt_excerpt

    started = start_app(data_text=json.dumps(data))
    assert started.started is True
    assert started.client is not None

    api_resp = started.client.get("/api/storage", params={"name": "ELIQUIS"})
    assert api_resp.status_code == 200
    assert api_resp.json()["results"][0]["storage_temperature_range"] == alt_excerpt

    page_resp = started.client.get("/", params={"name": "ELIQUIS"})
    assert page_resp.status_code == 200
    _assert_value_after_label(
        _parse_html(page_resp.text).visible_text, "Temperature:", alt_excerpt
    )


def test_VE_3_no_raw_markup_or_stack_traces(
    client: Any, fixed_clock: Any
) -> None:
    """VE-3: The page never reflects raw markup (AC-15). No error response
    contains a stack trace (AC-7, AC-15).
    """
    record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(record)
    fixed_clock.set(effective_from)

    raw_markup = "<script>alert(1)</script>"
    page_resp = client.get("/", params={"name": raw_markup})
    assert page_resp.status_code == 200
    assert raw_markup not in page_resp.text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in page_resp.text

    for path, params in (
        ("/api/storage", {}),
        ("/api/storage", {"name": ""}),
        ("/api/storage", {"name": "a" * 101}),
        ("/", {"name": ""}),
        ("/", {"name": "a" * 101}),
    ):
        err_resp = client.get(path, params=params)
        assert err_resp.status_code == 400
        _assert_no_stack_trace(err_resp.text)


def test_VE_4_answers_traceable_to_startup_version_labels(
    start_app: Any, fixed_clock: Any, caplog: pytest.LogCaptureFixture
) -> None:
    """VE-4: Answers are traceable. The version labels equal the values supplied
    at start-up, in the response and in the log entry (AC-16, AC-17).
    """
    record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(record)
    fixed_clock.set(effective_from)

    code_ver = "commit-code-111"
    data_ver = "commit-data-222"
    started = start_app(code_version=code_ver, clinical_data_version=data_ver)
    assert started.started is True
    assert started.client is not None

    with caplog.at_level(logging.INFO, logger="storage_lookup"):
        caplog.clear()
        api_resp = started.client.get("/api/storage", params={"name": "ELIQUIS"})

    assert api_resp.status_code == 200
    body = api_resp.json()
    assert body["code_version"] == code_ver
    assert body["clinical_data_version"] == data_ver

    logs = [r for r in caplog.records if r.name == "storage_lookup"]
    assert len(logs) == 1
    log_payload = json.loads(logs[0].getMessage())
    assert log_payload["code_version"] == code_ver
    assert log_payload["clinical_data_version"] == data_ver

    page_resp = started.client.get("/", params={"name": "ELIQUIS"})
    assert page_resp.status_code == 200
    visible = _parse_html(page_resp.text).visible_text
    _assert_value_after_label(visible, "Code version:", code_ver)
    _assert_value_after_label(visible, "Clinical-data version:", data_ver)


def test_VE_5_no_user_free_text_reaches_logs(
    client: Any, fixed_clock: Any, caplog: pytest.LogCaptureFixture
) -> None:
    """VE-5: No free text from the user reaches the logs (AC-17)."""
    record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(record)
    fixed_clock.set(effective_from)

    free_text = "synthetic-free-text-99Z"
    with caplog.at_level(logging.DEBUG):
        caplog.clear()
        client.get("/api/storage", params={"name": free_text})
        client.get("/", params={"name": free_text})
        client.get("/api/storage", params={"name": free_text + ("a" * 100)})
        client.get("/", params={"name": free_text + ("a" * 100)})

    for rec in caplog.records:
        assert free_text not in rec.getMessage()


def test_VE_6_approval_and_freshness_come_only_from_data_file(
    start_app: Any, fixed_clock: Any
) -> None:
    """VE-6: Approval and freshness come only from the data file.
    - `start_app` writes no dictionary, and the app still starts from the
      unmodified approved data file. This shows it never needs
      `DATA_DICTIONARY.md`.
    - With `start_app`, change only the record's `recheck_date` in
      `storage.json` to the day before the current date. The app starts, and
      `freshness.reasons` is `["past_recheck_date"]`.
    - Change only the record's `entry_status` to `Expired` ->
      `entry_not_approved`.
    """
    real_record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(real_record)
    fixed_clock.set(effective_from)

    # 1. Starts from unmodified approved data file with no dictionary written.
    started_unmodified = start_app()
    assert started_unmodified.started is True
    assert started_unmodified.client is not None

    # 2. Change only recheck_date to the day before current date -> starts & warns.
    data_stale = _load_approved_data()
    rec_stale = next(
        r for r in data_stale["records"] if r["product_id"] == "eliquis-tablet"
    )
    rec_stale["recheck_date"] = (
        effective_from - datetime.timedelta(days=1)
    ).isoformat()
    started_stale = start_app(data_text=json.dumps(data_stale))
    assert started_stale.started is True
    assert started_stale.client is not None

    resp = started_stale.client.get("/api/storage", params={"name": "ELIQUIS"})
    assert resp.status_code == 200
    freshness = resp.json()["results"][0]["freshness"]
    assert freshness["status"] == "not_reverified"
    assert freshness["reasons"] == ["past_recheck_date"]

    # 3. Change only entry_status to Expired -> entry_not_approved.
    data_expired = _load_approved_data()
    rec_expired = next(
        r for r in data_expired["records"] if r["product_id"] == "eliquis-tablet"
    )
    rec_expired["entry_status"] = "Expired"
    started_expired = start_app(data_text=json.dumps(data_expired))
    assert started_expired.started is False
    assert started_expired.client is None
    assert started_expired.error_code == "entry_not_approved"


# ---------------------------------------------------------------------------
# Golden set (docs/clinical/golden_sets/eliquis-storage-lookup.csv)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("row", _load_golden_set_params())
def test_golden_set_eliquis_storage_lookup(
    client: Any, fixed_clock: Any, row: dict[str, str]
) -> None:
    """Golden-set scenario loaded dynamically from
    docs/clinical/golden_sets/eliquis-storage-lookup.csv.
    """
    records_by_id = _load_records_by_id()
    eliquis_record = records_by_id["eliquis-tablet"]
    effective_from, _ = _assert_date_preconditions(eliquis_record)
    fixed_clock.set(effective_from)

    resp = client.get("/api/storage", params={"name": row["input_name"]})
    assert resp.status_code == int(row["expected_http_status"]), (
        f"{row['scenario_id']}: expected HTTP {row['expected_http_status']}, "
        f"got {resp.status_code}."
    )

    body = resp.json()
    _assert_version_labels_present(body)
    assert body["status"] == row["expected_status"], (
        f"{row['scenario_id']}: expected status {row['expected_status']!r}, "
        f"got {body['status']!r}."
    )

    raw_expected_ids = row["expected_product_ids"].strip()
    expected_ids = (
        [pid.strip() for pid in raw_expected_ids.split(";") if pid.strip()]
        if raw_expected_ids
        else []
    )
    actual_ids = [item["product_id"] for item in body["results"]]
    assert actual_ids == expected_ids, (
        f"{row['scenario_id']}: expected product_ids {expected_ids!r}, "
        f"got {actual_ids!r}."
    )

    if row["expected_status"] == "found":
        assert body["message"] is None
        assert body["error"] is None
        for item in body["results"]:
            _assert_product_matches_record(item, records_by_id[item["product_id"]])
            assert item["freshness"]["status"] == "current"
    elif row["expected_status"] == "not_found":
        assert body["results"] == []
        assert body["error"] is None
        assert body["message"] == NOT_FOUND_API_MESSAGE
    elif row["expected_status"] == "invalid_input":
        assert body["results"] == []
        assert body["query"] is None
        assert body["error"] is not None
        _assert_no_stack_trace(resp.text)
