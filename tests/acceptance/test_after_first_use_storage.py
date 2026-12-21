"""Acceptance tests for docs/specs/after-first-use-storage.md.

Black-box tests written strictly from the approved spec and approved clinical
data file (read-only). All tests interact with the app only through the
fixtures defined in the spec's Interface contract: `client`, `fixed_clock`,
`start_app`, and `caplog`.
"""

from __future__ import annotations

import copy
import datetime
import json
import logging
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_FILE = REPO_ROOT / "docs" / "clinical" / "data" / "storage.json"

ELIQUIS_DISPLAY_KEYS = (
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

CORE_DATA_KEYS = ELIQUIS_DISPLAY_KEYS + APPROVAL_KEYS

OPTIONAL_AFTER_FIRST_USE_KEYS = (
    "after_first_use_statement",
    "after_first_use_temperature_range",
    "after_first_use_duration",
)

DISPLAY_KEYS_15 = ELIQUIS_DISPLAY_KEYS + OPTIONAL_AFTER_FIRST_USE_KEYS

LABEL_AFU_STATEMENT = "Storage after first use:"
LABEL_AFU_TEMPERATURE = "Temperature after first use:"
LABEL_AFU_DURATION = "Storage period after first use:"

NEW_PAGE_LABELS = (
    LABEL_AFU_STATEMENT,
    LABEL_AFU_TEMPERATURE,
    LABEL_AFU_DURATION,
)

ALL_BLOCK_LABELS = (
    "Storage statement:",
    "Temperature:",
    "Excursions:",
    "Freezing:",
    "Light:",
    "Moisture:",
    LABEL_AFU_STATEMENT,
    LABEL_AFU_TEMPERATURE,
    LABEL_AFU_DURATION,
    "Source:",
    "Last verified:",
)

NOT_FOUND_API_MESSAGE = "No storage information found for this name."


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


def _build_eliquis_only_data() -> dict[str, Any]:
    """Build the Eliquis-only data file by filtering storage.json."""
    raw = _load_approved_data()
    eliquis_matches = [
        r for r in raw["records"] if r["product_id"] == "eliquis-tablet"
    ]
    assert len(eliquis_matches) == 1, (
        "Expected exactly one record with product_id 'eliquis-tablet' in "
        "docs/clinical/data/storage.json."
    )
    return {
        "field_entries": {
            key: copy.deepcopy(raw["field_entries"][key]) for key in CORE_DATA_KEYS
        },
        "records": [copy.deepcopy(eliquis_matches[0])],
    }


def _build_test_copy_data() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Build the spec's test copy data file from the Eliquis-only data file.

    Returns (data_dict, eliquis_record, test_copy_record).
    """
    data = _build_eliquis_only_data()
    eliquis_record = data["records"][0]

    test_copy = copy.deepcopy(eliquis_record)
    test_copy["product_id"] = "test-copy-a"
    test_copy["after_first_use_statement"] = test_copy["storage_statement"]
    test_copy["after_first_use_temperature_range"] = test_copy[
        "storage_temperature_range"
    ]
    test_copy["after_first_use_duration"] = None

    stmt_entry = data["field_entries"]["storage_statement"]
    for key in OPTIONAL_AFTER_FIRST_USE_KEYS:
        data["field_entries"][key] = copy.deepcopy(stmt_entry)

    data["records"] = [eliquis_record, test_copy]
    return data, eliquis_record, test_copy


def _assert_date_preconditions(
    record: dict[str, Any],
) -> tuple[datetime.date, datetime.date]:
    """Check the Eliquis spec's two date preconditions."""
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


def _assert_excursion_precondition(record: dict[str, Any]) -> None:
    """Check AC-9's precondition for the wrong-statement excerpt test."""
    excursion = record["storage_excursion"]
    temp_range = record["storage_temperature_range"]
    assert excursion is not None, (
        "Broken AC-9 precondition: eliquis-tablet storage_excursion must not be null."
    )
    assert temp_range not in excursion, (
        "Broken AC-9 precondition: eliquis-tablet storage_excursion must not "
        f"contain storage_temperature_range ({temp_range!r} found in {excursion!r})."
    )


def _extract_last_verified(record: dict[str, Any]) -> str:
    prefix = "Approved by Founder "
    verification = record["entry_verification"]
    assert verification.startswith(prefix), (
        f"Expected entry_verification to start with {prefix!r}, got {verification!r}."
    )
    return verification[len(prefix) :]


def _assert_version_labels_present(body: dict[str, Any]) -> None:
    for key in ("code_version", "clinical_data_version"):
        assert key in body, f"Missing version field {key!r} in response."
        assert isinstance(body[key], str) and body[key].strip() != "", (
            f"Expected non-empty string for {key!r}, got {body[key]!r}."
        )


def _assert_eliquis_product_result(
    product: dict[str, Any], eliquis_record: dict[str, Any]
) -> None:
    """Assert AC-1 contract for a product without after-first-use storage."""
    assert set(product.keys()) == set(DISPLAY_KEYS_15) | {"freshness"}, (
        f"Unexpected keys in ProductResult: {sorted(product.keys())!r}."
    )
    for key in ELIQUIS_DISPLAY_KEYS:
        assert product[key] == eliquis_record[key], (
            f"Display key {key!r} mismatch: expected {eliquis_record[key]!r}, "
            f"got {product[key]!r}."
        )
    for key in OPTIONAL_AFTER_FIRST_USE_KEYS:
        assert product[key] is None, (
            f"Expected {key!r} to be null for eliquis-tablet, got {product[key]!r}."
        )
    for key in APPROVAL_KEYS:
        assert key not in product, (
            f"Approval key {key!r} must not appear at top level of ProductResult."
        )
    assert isinstance(product["freshness"], dict)


def _assert_full_product_result(
    product: dict[str, Any], record: dict[str, Any]
) -> None:
    """Assert ProductResult matches all 15 display keys on a record with optional keys."""
    assert set(product.keys()) == set(DISPLAY_KEYS_15) | {"freshness"}, (
        f"Unexpected keys in ProductResult: {sorted(product.keys())!r}."
    )
    for key in DISPLAY_KEYS_15:
        assert product[key] == record[key], (
            f"Display key {key!r} mismatch: expected {record[key]!r}, "
            f"got {product[key]!r}."
        )
    for key in APPROVAL_KEYS:
        assert key not in product, (
            f"Approval key {key!r} must not appear at top level of ProductResult."
        )
    assert isinstance(product["freshness"], dict)


class _PageParser(HTMLParser):
    """Minimal standard-library HTML parser for black-box page assertions."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._ignored_depth = 0
        self.text_parts: list[str] = []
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

        if tag_lower == "a":
            self._current_link = {"href": attr_map.get("href"), "text_parts": []}
            self.links.append(self._current_link)

    def handle_endtag(self, tag: str) -> None:
        tag_lower = tag.lower()
        if tag_lower in ("script", "style") and self._ignored_depth > 0:
            self._ignored_depth -= 1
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


def _find_all_positions(text: str, needle: str) -> list[int]:
    positions: list[int] = []
    start = 0
    while True:
        idx = text.find(needle, start)
        if idx == -1:
            break
        positions.append(idx)
        start = idx + len(needle)
    return positions


def _assert_value_after_label(
    text: str, label: str, expected_value: str
) -> None:
    assert label in text, f"Expected label {label!r} on page."
    after_label = text.split(label, 1)[1]
    assert expected_value in after_label, (
        f"Expected {expected_value!r} to appear after {label!r}."
    )


def _extract_value_segment(text: str, label: str) -> str:
    """Return text immediately after `label` up to the next known block label."""
    assert label in text, f"Expected label {label!r} in section."
    after = text.split(label, 1)[1]
    cut = len(after)
    for other in ALL_BLOCK_LABELS:
        if other == label:
            continue
        pos = after.find(other)
        if pos != -1 and pos < cut:
            cut = pos
    return after[:cut].strip()


def _locate_two_result_blocks(visible: str) -> dict[str, Any]:
    """Locate the two ordered result blocks (eliquis-tablet, then test-copy-a)
    on `GET /?name=apixaban` using invariant section labels.
    """
    stmt_positions = _find_all_positions(visible, "Storage statement:")
    temp_positions = _find_all_positions(visible, "Temperature:")
    source_positions = _find_all_positions(visible, "Source:")

    assert len(stmt_positions) == 2, (
        f"Expected 2 'Storage statement:' labels, found {len(stmt_positions)}."
    )
    assert len(temp_positions) == 2, (
        f"Expected 2 'Temperature:' labels, found {len(temp_positions)}."
    )
    assert len(source_positions) == 2, (
        f"Expected 2 'Source:' labels, found {len(source_positions)}."
    )

    s1, s2 = stmt_positions
    t1, t2 = temp_positions
    src1, src2 = source_positions

    assert s1 < src1 and t1 < src1, (
        "Expected block 1 Storage statement and Temperature before block 1 Source."
    )
    assert src1 < s2 < src2 and src1 < t2 < src2, (
        "Expected block 2 Storage statement and Temperature after block 1 Source "
        "and before block 2 Source."
    )

    after_unopened_2 = max(s2, t2)
    return {
        "s1": s1,
        "t1": t1,
        "src1": src1,
        "s2": s2,
        "t2": t2,
        "src2": src2,
        "before_block2_storage": visible[: min(s2, t2)],
        "block2_after_unopened": visible[after_unopened_2:src2],
    }


# ---------------------------------------------------------------------------
# Products without after-first-use storage (AC-1 through AC-3)
# ---------------------------------------------------------------------------


def test_AC_1_eliquis_json_has_three_null_optional_keys_and_no_other_new_keys(
    client: Any, fixed_clock: Any
) -> None:
    """AC-1: Given the current date, when `name=ELIQUIS` through `client`:
    - the Eliquis spec's AC-1 still holds (HTTP 200, `found`, one result
      `eliquis-tablet`, the 12 display keys equal the record, no approval key
      at the top level);
    - `results[0]` also has each of the 3 optional keys, each exactly `null`;
    - `results[0]` has no other new key. Its keys are exactly the 15 display
      keys plus `freshness`.
    """
    eliquis_record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(eliquis_record)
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
    _assert_eliquis_product_result(product, eliquis_record)


def test_AC_2_eliquis_page_unchanged_and_omits_new_labels(
    client: Any, fixed_clock: Any
) -> None:
    """AC-2: The Eliquis page is unchanged. For `GET /?name=Eliquis` at the
    current date:
    - the Eliquis spec's AC-9 and AC-10 still hold;
    - none of the 3 new page labels appears anywhere in the response's
      visible text.
    """
    eliquis_record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(eliquis_record)
    fixed_clock.set(effective_from)

    resp = client.get("/", params={"name": "Eliquis"})
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/html")

    parsed = _parse_html(resp.text)
    visible = parsed.visible_text

    # Eliquis AC-9
    assert eliquis_record["brand_name"] in visible
    assert eliquis_record["generic_name"] in visible
    assert eliquis_record["dosage_form"] in visible
    _assert_value_after_label(
        visible, "Storage statement:", eliquis_record["storage_statement"]
    )
    _assert_value_after_label(
        visible, "Temperature:", eliquis_record["storage_temperature_range"]
    )
    for key, label in (
        ("storage_excursion", "Excursions:"),
        ("do_not_freeze", "Freezing:"),
        ("protect_from_light", "Light:"),
        ("protect_from_moisture", "Moisture:"),
    ):
        value = eliquis_record[key]
        if value is not None:
            _assert_value_after_label(visible, label, value)
        else:
            assert label not in visible

    # Eliquis AC-10
    hrefs = [link["href"] for link in parsed.links]
    assert eliquis_record["label_url"] in hrefs
    _assert_value_after_label(visible, "Source:", eliquis_record["label_version"])

    # None of the 3 new page labels appears anywhere in visible text
    for new_label in NEW_PAGE_LABELS:
        assert new_label not in visible, (
            f"Label {new_label!r} must not appear on Eliquis page."
        )


def test_AC_3_data_file_without_optional_keys_starts_and_returns_ac1_result(
    start_app: Any, fixed_clock: Any
) -> None:
    """AC-3: A data file with no optional keys still starts. With `start_app`
    and the Eliquis-only data file:
    - `started` is `True`;
    - `name=ELIQUIS` returns the AC-1 result, with the 3 optional keys `null`.

    The Eliquis record in `storage.json` carries none of the 3 optional keys,
    before and after the data pull request.
    """
    live_eliquis = _load_eliquis_record()
    for opt_key in OPTIONAL_AFTER_FIRST_USE_KEYS:
        assert opt_key not in live_eliquis, (
            f"Eliquis record in storage.json must not carry optional key {opt_key!r}."
        )

    eliquis_only = _build_eliquis_only_data()
    eliquis_record = eliquis_only["records"][0]
    effective_from, _ = _assert_date_preconditions(eliquis_record)
    fixed_clock.set(effective_from)

    started = start_app(data_text=json.dumps(eliquis_only))
    assert started.started is True
    assert started.client is not None
    assert started.error_code is None

    resp = started.client.get("/api/storage", params={"name": "ELIQUIS"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "found"
    assert body["query"] == "ELIQUIS"
    assert body["message"] is None
    assert body["error"] is None
    _assert_version_labels_present(body)
    assert len(body["results"]) == 1
    assert body["results"][0]["product_id"] == "eliquis-tablet"
    _assert_eliquis_product_result(body["results"][0], eliquis_record)


# ---------------------------------------------------------------------------
# Products with after-first-use storage (AC-4 through AC-7)
# ---------------------------------------------------------------------------


def test_AC_4_json_returns_test_copy_with_after_first_use_and_eliquis_with_nulls(
    start_app: Any, fixed_clock: Any
) -> None:
    """AC-4: JSON. With `start_app` and the test copy, at the current date,
    `name=apixaban` returns `found` with two results, `eliquis-tablet` then
    `test-copy-a`:
    - for `test-copy-a`, each of the 15 display keys equals the test copy's
      value exactly (`after_first_use_duration` is `null`);
    - for `eliquis-tablet`, the 3 optional keys are `null`.
    """
    data, eliquis_record, test_copy = _build_test_copy_data()
    effective_from, _ = _assert_date_preconditions(eliquis_record)
    fixed_clock.set(effective_from)

    started = start_app(data_text=json.dumps(data))
    assert started.started is True
    assert started.client is not None
    assert started.error_code is None

    resp = started.client.get("/api/storage", params={"name": "apixaban"})
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("application/json")

    body = resp.json()
    assert body["status"] == "found"
    assert body["query"] == "apixaban"
    assert body["message"] is None
    assert body["error"] is None
    _assert_version_labels_present(body)

    assert [r["product_id"] for r in body["results"]] == [
        "eliquis-tablet",
        "test-copy-a",
    ]
    _assert_eliquis_product_result(body["results"][0], eliquis_record)
    _assert_full_product_result(body["results"][1], test_copy)
    assert body["results"][1]["after_first_use_duration"] is None


def test_AC_5_page_shows_after_first_use_for_test_copy_and_omits_for_eliquis(
    start_app: Any, fixed_clock: Any
) -> None:
    """AC-5: Page. With the same app, `GET /?name=apixaban`:
    - `test-copy-a`'s result block shows `Storage after first use:` followed
      by its `after_first_use_statement`;
    - it shows `Temperature after first use:` followed by its
      `after_first_use_temperature_range`;
    - `Storage period after first use:` does not appear in that block,
      because the value is `null`;
    - within the block, the after-first-use labels appear after
      `Storage statement:` and `Temperature:` and before `Source:`;
    - `eliquis-tablet`'s block shows none of the 3 new labels.
    """
    data, eliquis_record, test_copy = _build_test_copy_data()
    effective_from, _ = _assert_date_preconditions(eliquis_record)
    fixed_clock.set(effective_from)

    started = start_app(data_text=json.dumps(data))
    assert started.started is True
    assert started.client is not None

    resp = started.client.get("/", params={"name": "apixaban"})
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/html")

    visible = _parse_html(resp.text).visible_text
    blocks = _locate_two_result_blocks(visible)
    block2_section = blocks["block2_after_unopened"]

    # eliquis-tablet's block shows none of the 3 new labels
    for label in NEW_PAGE_LABELS:
        assert label not in blocks["before_block2_storage"], (
            f"Label {label!r} must not appear in eliquis-tablet's block."
        )

    # Exactly one occurrence of the two non-null after-first-use labels,
    # both inside test-copy-a's block after Storage statement & Temperature
    # and before Source.
    assert visible.count(LABEL_AFU_STATEMENT) == 1
    assert visible.count(LABEL_AFU_TEMPERATURE) == 1
    assert LABEL_AFU_DURATION not in visible

    assert (
        test_copy["after_first_use_statement"]
        in _extract_value_segment(block2_section, LABEL_AFU_STATEMENT)
    )
    assert (
        test_copy["after_first_use_temperature_range"]
        in _extract_value_segment(block2_section, LABEL_AFU_TEMPERATURE)
    )


def test_AC_6_page_shows_non_null_after_first_use_duration(
    start_app: Any, fixed_clock: Any
) -> None:
    """AC-6: Page, with a non-null period. As AC-5, but with the test copy's
    `after_first_use_duration` set to the copy's own
    `storage_temperature_range` (any exact excerpt of the copy's
    `after_first_use_statement` works). `Storage period after first use:`
    appears in `test-copy-a`'s block, followed by that value.
    """
    data, eliquis_record, test_copy = _build_test_copy_data()
    effective_from, _ = _assert_date_preconditions(eliquis_record)
    fixed_clock.set(effective_from)

    test_copy["after_first_use_duration"] = test_copy["storage_temperature_range"]

    started = start_app(data_text=json.dumps(data))
    assert started.started is True
    assert started.client is not None

    # Verify JSON carries the non-null duration as well
    api_resp = started.client.get("/api/storage", params={"name": "apixaban"})
    assert api_resp.status_code == 200
    api_results = api_resp.json()["results"]
    assert api_results[0]["after_first_use_duration"] is None
    assert (
        api_results[1]["after_first_use_duration"]
        == test_copy["after_first_use_duration"]
    )

    page_resp = started.client.get("/", params={"name": "apixaban"})
    assert page_resp.status_code == 200
    assert page_resp.headers["content-type"].startswith("text/html")

    visible = _parse_html(page_resp.text).visible_text
    blocks = _locate_two_result_blocks(visible)
    block2_section = blocks["block2_after_unopened"]

    for label in NEW_PAGE_LABELS:
        assert label not in blocks["before_block2_storage"], (
            f"Label {label!r} must not appear in eliquis-tablet's block."
        )
        assert visible.count(label) == 1, (
            f"Expected {label!r} exactly once on the page."
        )

    assert (
        test_copy["after_first_use_statement"]
        in _extract_value_segment(block2_section, LABEL_AFU_STATEMENT)
    )
    assert (
        test_copy["after_first_use_temperature_range"]
        in _extract_value_segment(block2_section, LABEL_AFU_TEMPERATURE)
    )
    assert (
        test_copy["after_first_use_duration"]
        in _extract_value_segment(block2_section, LABEL_AFU_DURATION)
    )


def test_AC_7_page_escapes_after_first_use_values_and_user_input(
    start_app: Any, fixed_clock: Any
) -> None:
    """AC-7: Escaping. The page escapes after-first-use values like every other
    value: no `|safe`, no `Markup`. There is no new user input. Reviewed in
    code (Review focus 3), and covered by the Eliquis AC-15 tests, which still
    pass.
    """
    data, eliquis_record, test_copy = _build_test_copy_data()
    effective_from, _ = _assert_date_preconditions(eliquis_record)
    fixed_clock.set(effective_from)

    xss_probe = "<script>alert(1)</script>"
    escaped_probe = "&lt;script&gt;alert(1)&lt;/script&gt;"
    test_copy["after_first_use_statement"] = (
        f"{test_copy['storage_statement']} {xss_probe}"
    )
    test_copy["after_first_use_temperature_range"] = xss_probe
    test_copy["after_first_use_duration"] = xss_probe

    started = start_app(data_text=json.dumps(data))
    assert started.started is True
    assert started.client is not None

    resp = started.client.get("/", params={"name": "apixaban"})
    assert resp.status_code == 200
    assert xss_probe not in resp.text, (
        "Raw HTML/script from after-first-use fields must never appear unescaped."
    )
    assert resp.text.count(escaped_probe) >= 3, (
        "Expected all three after-first-use fields to be HTML-escaped on the page."
    )
    parsed = _parse_html(resp.text)
    assert not any(tag == "script" for tag, _ in parsed.tags)

    # Also verify user-input escaping still holds (Eliquis AC-15)
    user_resp = started.client.get("/", params={"name": xss_probe})
    assert user_resp.status_code == 200
    assert xss_probe not in user_resp.text
    assert escaped_probe in user_resp.text


# ---------------------------------------------------------------------------
# Freshness (AC-8)
# ---------------------------------------------------------------------------


def test_AC_8_after_first_use_follows_record_freshness(
    start_app: Any, fixed_clock: Any
) -> None:
    """AC-8: The after-first-use values follow their record's freshness. With
    `start_app` and the test copy, and `fixed_clock` set to the test copy's
    `recheck_date` plus 1 day, `name=apixaban`:
    - `test-copy-a`'s `freshness.status` is `"not_reverified"`, with reasons
      `["past_recheck_date"]`;
    - its 3 optional keys are still returned with the test copy's values
      (not withheld);
    - the page shows `Not re-verified since <last_verified>.` inside
      `test-copy-a`'s block, together with `Storage after first use:`.
    """
    data, eliquis_record, test_copy = _build_test_copy_data()
    _, recheck_date = _assert_date_preconditions(eliquis_record)
    last_verified = _extract_last_verified(test_copy)
    expected_warning = f"Not re-verified since {last_verified}."

    started = start_app(data_text=json.dumps(data))
    assert started.started is True
    assert started.client is not None

    fixed_clock.set(recheck_date + datetime.timedelta(days=1))

    api_resp = started.client.get("/api/storage", params={"name": "apixaban"})
    assert api_resp.status_code == 200
    results = api_resp.json()["results"]
    assert [r["product_id"] for r in results] == ["eliquis-tablet", "test-copy-a"]

    copy_result = results[1]
    _assert_full_product_result(copy_result, test_copy)
    assert copy_result["freshness"]["status"] == "not_reverified"
    assert copy_result["freshness"]["reasons"] == ["past_recheck_date"]
    assert copy_result["freshness"]["warning"] == expected_warning

    page_resp = started.client.get("/", params={"name": "apixaban"})
    assert page_resp.status_code == 200
    visible = _parse_html(page_resp.text).visible_text
    blocks = _locate_two_result_blocks(visible)

    warning_positions = _find_all_positions(visible, expected_warning)
    assert len(warning_positions) == 2, (
        f"Expected warning {expected_warning!r} once per stale result block, "
        f"found {len(warning_positions)}."
    )
    assert warning_positions[1] > blocks["src1"], (
        "Expected second freshness warning inside test-copy-a's block."
    )
    assert (
        test_copy["after_first_use_statement"]
        in _extract_value_segment(blocks["block2_after_unopened"], LABEL_AFU_STATEMENT)
    )
    assert (
        test_copy["after_first_use_temperature_range"]
        in _extract_value_segment(
            blocks["block2_after_unopened"], LABEL_AFU_TEMPERATURE
        )
    )


def test_AC_8_only_test_copy_past_recheck_date_warns_without_withholding(
    start_app: Any, fixed_clock: Any
) -> None:
    """AC-8 (isolation check): When only `test-copy-a` is past its re-check
    date while `eliquis-tablet` is current, the warning appears only in
    `test-copy-a`'s block, and its after-first-use values are not withheld.
    """
    data, eliquis_record, test_copy = _build_test_copy_data()
    effective_from, _ = _assert_date_preconditions(eliquis_record)
    last_verified = _extract_last_verified(test_copy)
    expected_warning = f"Not re-verified since {last_verified}."

    # Make only test-copy-a expire after effective_from (eliquis-tablet's
    # recheck_date is >= effective_from + 2 days by precondition).
    test_copy["recheck_date"] = effective_from.isoformat()

    started = start_app(data_text=json.dumps(data))
    assert started.started is True
    assert started.client is not None

    fixed_clock.set(effective_from + datetime.timedelta(days=1))

    api_resp = started.client.get("/api/storage", params={"name": "apixaban"})
    assert api_resp.status_code == 200
    results = api_resp.json()["results"]
    assert results[0]["freshness"]["status"] == "current"
    assert results[0]["freshness"]["reasons"] == []
    assert results[1]["freshness"]["status"] == "not_reverified"
    assert results[1]["freshness"]["reasons"] == ["past_recheck_date"]
    assert results[1]["freshness"]["warning"] == expected_warning
    _assert_full_product_result(results[1], test_copy)

    page_resp = started.client.get("/", params={"name": "apixaban"})
    assert page_resp.status_code == 200
    visible = _parse_html(page_resp.text).visible_text
    blocks = _locate_two_result_blocks(visible)

    warning_positions = _find_all_positions(visible, expected_warning)
    assert len(warning_positions) == 1
    assert warning_positions[0] > blocks["src1"], (
        "Warning must appear in test-copy-a's block, not eliquis-tablet's."
    )
    assert (
        test_copy["after_first_use_statement"]
        in _extract_value_segment(blocks["block2_after_unopened"], LABEL_AFU_STATEMENT)
    )


# ---------------------------------------------------------------------------
# Start-up checks (AC-9 through AC-11)
# ---------------------------------------------------------------------------


def _build_ac9_invalid_cases() -> list[Any]:
    """Generate all AC-9 invalid data-file cases (except wrong-statement excerpt,
    which has its own precondition-checked test).
    """
    cases: list[Any] = []

    def add_from_test_copy(case_id: str, mutator: Any) -> None:
        data, _, test_copy = _build_test_copy_data()
        mutator(data, test_copy)
        cases.append(pytest.param(json.dumps(data), id=case_id))

    def add_from_eliquis_only(case_id: str, mutator: Any) -> None:
        data = _build_eliquis_only_data()
        eliquis_record = data["records"][0]
        mutator(data, eliquis_record)
        cases.append(pytest.param(json.dumps(data), id=case_id))

    # Partial group: remove one of the 3 optional keys from test-copy-a and
    # remove its field_entries entry too (3 cases)
    for opt_key in OPTIONAL_AFTER_FIRST_USE_KEYS:
        add_from_test_copy(
            f"partial_group_missing_{opt_key}",
            lambda d, tc, k=opt_key: (tc.pop(k), d["field_entries"].pop(k)),
        )

    # Partial group: starting from Eliquis-only, add only after_first_use_duration
    # (value null) to the Eliquis record, plus its field_entries entry
    add_from_eliquis_only(
        "partial_group_only_after_first_use_duration_on_eliquis",
        lambda d, rec: (
            rec.__setitem__("after_first_use_duration", None),
            d["field_entries"].__setitem__(
                "after_first_use_duration",
                copy.deepcopy(d["field_entries"]["storage_statement"]),
            ),
        ),
    )

    # Partial group: additional single-key additions on Eliquis-only
    add_from_eliquis_only(
        "partial_group_only_after_first_use_statement_on_eliquis",
        lambda d, rec: (
            rec.__setitem__("after_first_use_statement", rec["storage_statement"]),
            d["field_entries"].__setitem__(
                "after_first_use_statement",
                copy.deepcopy(d["field_entries"]["storage_statement"]),
            ),
        ),
    )
    add_from_eliquis_only(
        "partial_group_only_after_first_use_temperature_range_on_eliquis",
        lambda d, rec: (
            rec.__setitem__("after_first_use_temperature_range", None),
            d["field_entries"].__setitem__(
                "after_first_use_temperature_range",
                copy.deepcopy(d["field_entries"]["storage_statement"]),
            ),
        ),
    )

    # Statement: null, "", a number, leading space, trailing space
    add_from_test_copy(
        "statement_null",
        lambda _, tc: tc.__setitem__("after_first_use_statement", None),
    )
    add_from_test_copy(
        "statement_empty",
        lambda _, tc: tc.__setitem__("after_first_use_statement", ""),
    )
    add_from_test_copy(
        "statement_number",
        lambda _, tc: tc.__setitem__("after_first_use_statement", 123),
    )
    add_from_test_copy(
        "statement_leading_space",
        lambda _, tc: tc.__setitem__(
            "after_first_use_statement", " " + tc["after_first_use_statement"]
        ),
    )
    add_from_test_copy(
        "statement_trailing_space",
        lambda _, tc: tc.__setitem__(
            "after_first_use_statement", tc["after_first_use_statement"] + " "
        ),
    )

    # Excerpt fields: "", number, or not inside after_first_use_statement
    for excerpt_key in (
        "after_first_use_temperature_range",
        "after_first_use_duration",
    ):
        add_from_test_copy(
            f"{excerpt_key}_empty_string",
            lambda _, tc, k=excerpt_key: tc.__setitem__(k, ""),
        )
        add_from_test_copy(
            f"{excerpt_key}_number",
            lambda _, tc, k=excerpt_key: tc.__setitem__(k, 56),
        )
        add_from_test_copy(
            f"{excerpt_key}_not_in_statement",
            lambda _, tc, k=excerpt_key: tc.__setitem__(
                k, tc["after_first_use_statement"] + "X"
            ),
        )

    # field_entries mismatch: test copy present, field_entries lacks an optional key
    for opt_key in OPTIONAL_AFTER_FIRST_USE_KEYS:
        add_from_test_copy(
            f"field_entries_missing_{opt_key}",
            lambda d, _, k=opt_key: d["field_entries"].pop(k),
        )

    # field_entries mismatch: Eliquis-only file carries an unused optional key
    for opt_key in OPTIONAL_AFTER_FIRST_USE_KEYS:
        add_from_eliquis_only(
            f"field_entries_unused_{opt_key}",
            lambda d, _, k=opt_key: d["field_entries"].__setitem__(
                k, copy.deepcopy(d["field_entries"]["storage_statement"])
            ),
        )

    # Malformed field_entries shape on an optional key
    add_from_test_copy(
        "field_entries_optional_malformed_status",
        lambda d, _: d["field_entries"]["after_first_use_statement"].__setitem__(
            "status", "Pending"
        ),
    )
    add_from_test_copy(
        "field_entries_optional_malformed_verification",
        lambda d, _: d["field_entries"]["after_first_use_duration"].__setitem__(
            "verification", "Approved 2026-12-21"
        ),
    )

    # Unknown keys are still refused (Eliquis AC-18 extra_key & unexpected_key)
    add_from_test_copy(
        "unknown_record_extra_key",
        lambda _, tc: tc.__setitem__("extra_key", "value"),
    )
    add_from_test_copy(
        "unknown_field_entries_unexpected_key",
        lambda d, _: d["field_entries"].__setitem__(
            "unexpected_key",
            copy.deepcopy(d["field_entries"]["storage_statement"]),
        ),
    )

    return cases


@pytest.mark.parametrize("mutated_data_text", _build_ac9_invalid_cases())
def test_AC_9_invalid_after_first_use_data_refuses_start(
    start_app: Any, mutated_data_text: str
) -> None:
    """AC-9: Each case uses `start_app` and expects `started` `False`, `client`
    `None`, and `error_code` `data_file_invalid`. Covers:
    - Partial group (removing 1 of 3 keys or adding only 1 key);
    - Statement (`null`, `""`, number, leading or trailing space);
    - Excerpt fields (`""`, number, or not inside `after_first_use_statement`);
    - `field_entries` mismatch (missing used optional key, or carrying unused
      optional key);
    - Unknown keys (`extra_key`, `unexpected_key`).
    """
    res = start_app(data_text=mutated_data_text)
    assert res.started is False
    assert res.client is None
    assert res.error_code == "data_file_invalid"


@pytest.mark.parametrize(
    "excerpt_field",
    ["after_first_use_temperature_range", "after_first_use_duration"],
)
def test_AC_9_excerpt_checked_against_after_first_use_statement_only(
    start_app: Any, excerpt_field: str
) -> None:
    """AC-9: Excerpt of the wrong statement. Set `test-copy-a`'s
    `after_first_use_statement` to the copy's own `storage_excursion` value,
    and keep `after_first_use_temperature_range` (or `after_first_use_duration`)
    as `storage_temperature_range`. The range is still inside
    `storage_statement` but not inside the new `after_first_use_statement`, so
    start-up must fail with `data_file_invalid`.
    """
    data, eliquis_record, test_copy = _build_test_copy_data()
    _assert_excursion_precondition(eliquis_record)

    test_copy["after_first_use_statement"] = test_copy["storage_excursion"]
    test_copy["after_first_use_temperature_range"] = None
    test_copy["after_first_use_duration"] = None
    test_copy[excerpt_field] = test_copy["storage_temperature_range"]

    # Confirm the range is indeed still inside storage_statement, not inside
    # after_first_use_statement.
    assert test_copy[excerpt_field] in test_copy["storage_statement"]
    assert test_copy[excerpt_field] not in test_copy["after_first_use_statement"]

    res = start_app(data_text=json.dumps(data))
    assert res.started is False
    assert res.client is None
    assert res.error_code == "data_file_invalid"


@pytest.mark.parametrize(
    ("field_name", "attr", "bad_value"),
    [
        ("after_first_use_duration", "status", "Draft"),
        ("after_first_use_duration", "status", "Expired"),
        ("after_first_use_duration", "status", "Replaced"),
        ("after_first_use_duration", "verification", "UNVERIFIED"),
        ("after_first_use_statement", "status", "Draft"),
        ("after_first_use_statement", "verification", "UNVERIFIED"),
        ("after_first_use_temperature_range", "status", "Expired"),
        ("after_first_use_temperature_range", "verification", "UNVERIFIED"),
    ],
)
def test_AC_10_unapproved_optional_field_entry_refuses_start(
    start_app: Any, field_name: str, attr: str, bad_value: str
) -> None:
    """AC-10: Approval. With the test copy data file, set
    `field_entries["after_first_use_duration"]` to `Draft`, `Expired`, or
    `Replaced`, or its verification to `UNVERIFIED`. Each refuses start-up with
    `entry_not_approved`.
    """
    data, _, _ = _build_test_copy_data()
    data["field_entries"][field_name][attr] = bad_value

    res = start_app(data_text=json.dumps(data))
    assert res.started is False
    assert res.client is None
    assert res.error_code == "entry_not_approved"


def test_AC_10_data_file_invalid_beats_unapproved_optional_field_entry(
    start_app: Any,
) -> None:
    """AC-10: Because the data-file check runs first, any AC-9 problem in the
    same file wins and gives `data_file_invalid`.
    """
    # Case 1: unapproved duration entry + excerpt not in statement
    data_excerpt, _, test_copy_excerpt = _build_test_copy_data()
    data_excerpt["field_entries"]["after_first_use_duration"]["status"] = "Draft"
    test_copy_excerpt["after_first_use_temperature_range"] = (
        test_copy_excerpt["after_first_use_statement"] + "X"
    )
    res_excerpt = start_app(data_text=json.dumps(data_excerpt))
    assert res_excerpt.started is False
    assert res_excerpt.client is None
    assert res_excerpt.error_code == "data_file_invalid"

    # Case 2: unapproved duration entry + partial group
    data_partial, _, test_copy_partial = _build_test_copy_data()
    data_partial["field_entries"]["after_first_use_duration"]["status"] = "Expired"
    test_copy_partial.pop("after_first_use_statement")
    data_partial["field_entries"].pop("after_first_use_statement")
    res_partial = start_app(data_text=json.dumps(data_partial))
    assert res_partial.started is False
    assert res_partial.client is None
    assert res_partial.error_code == "data_file_invalid"


def test_AC_11_startup_check_order_unchanged_with_optional_fields(
    start_app: Any,
) -> None:
    """AC-11: The start-up check order and every existing Eliquis AC-18 case
    are unchanged.
    """
    # Group 1 (version label missing) beats Group 2 (invalid data file) and
    # Group 3 (unapproved entry).
    data_bad, _, test_copy = _build_test_copy_data()
    test_copy["after_first_use_statement"] = ""
    data_bad["field_entries"]["after_first_use_duration"]["status"] = "Draft"

    res_v_vs_data = start_app(
        data_text=json.dumps(data_bad), code_version=None
    )
    assert res_v_vs_data.started is False
    assert res_v_vs_data.client is None
    assert res_v_vs_data.error_code == "version_label_missing"

    res_v_vs_missing = start_app(
        data_file_present=False, clinical_data_version=None
    )
    assert res_v_vs_missing.started is False
    assert res_v_vs_missing.client is None
    assert res_v_vs_missing.error_code == "version_label_missing"

    # Group 2 (data_file_invalid) beats Group 3 (entry_not_approved).
    res_data_vs_approval = start_app(data_text=json.dumps(data_bad))
    assert res_data_vs_approval.started is False
    assert res_data_vs_approval.client is None
    assert res_data_vs_approval.error_code == "data_file_invalid"


# ---------------------------------------------------------------------------
# Traceability (AC-12)
# ---------------------------------------------------------------------------


def test_AC_12_logs_and_version_labels_unchanged_for_after_first_use_results(
    start_app: Any, fixed_clock: Any, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-12: Log records are unchanged: the same keys, one per lookup, no
    search term. A lookup that returns `test-copy-a` logs it in `product_ids`
    like any other product. Version labels are on every answer, as before.
    """
    data, eliquis_record, _ = _build_test_copy_data()
    effective_from, recheck_date = _assert_date_preconditions(eliquis_record)

    code_ver = "afu-code-111"
    data_ver = "afu-data-222"
    started = start_app(
        data_text=json.dumps(data),
        code_version=code_ver,
        clinical_data_version=data_ver,
    )
    assert started.started is True
    assert started.client is not None

    expected_log_keys = {
        "event",
        "route",
        "outcome",
        "product_ids",
        "not_reverified_product_ids",
        "code_version",
        "clinical_data_version",
    }

    # Current date: API and page both log eliquis-tablet and test-copy-a
    fixed_clock.set(effective_from)
    for path, route_name in (("/api/storage", "api"), ("/", "page")):
        with caplog.at_level(logging.INFO, logger="storage_lookup"):
            caplog.clear()
            resp = started.client.get(path, params={"name": "apixaban"})

        assert resp.status_code == 200
        records = [r for r in caplog.records if r.name == "storage_lookup"]
        assert len(records) == 1
        assert records[0].levelno == logging.INFO

        payload = json.loads(records[0].getMessage())
        assert set(payload.keys()) == expected_log_keys
        assert payload["event"] == "storage_lookup"
        assert payload["route"] == route_name
        assert payload["outcome"] == "found"
        assert payload["product_ids"] == ["eliquis-tablet", "test-copy-a"]
        assert payload["not_reverified_product_ids"] == []
        assert payload["code_version"] == code_ver
        assert payload["clinical_data_version"] == data_ver

        if route_name == "api":
            body = resp.json()
            assert body["code_version"] == code_ver
            assert body["clinical_data_version"] == data_ver
        else:
            visible = _parse_html(resp.text).visible_text
            _assert_value_after_label(visible, "Code version:", code_ver)
            _assert_value_after_label(visible, "Clinical-data version:", data_ver)

    # Past recheck_date: test-copy-a is logged in not_reverified_product_ids
    fixed_clock.set(recheck_date + datetime.timedelta(days=1))
    with caplog.at_level(logging.INFO, logger="storage_lookup"):
        caplog.clear()
        started.client.get("/api/storage", params={"name": "apixaban"})

    stale_records = [r for r in caplog.records if r.name == "storage_lookup"]
    assert len(stale_records) == 1
    stale_payload = json.loads(stale_records[0].getMessage())
    assert stale_payload["product_ids"] == ["eliquis-tablet", "test-copy-a"]
    assert stale_payload["not_reverified_product_ids"] == [
        "eliquis-tablet",
        "test-copy-a",
    ]

    # Search term is never logged
    sentinel = "zz-afu-term-9K"
    with caplog.at_level(logging.DEBUG):
        caplog.clear()
        started.client.get("/api/storage", params={"name": sentinel})
        started.client.get("/", params={"name": sentinel})
    for rec in caplog.records:
        assert sentinel not in rec.getMessage()


# ---------------------------------------------------------------------------
# Verification expectations (VE-1 through VE-3)
# ---------------------------------------------------------------------------


def test_VE_1_eliquis_regression_api_and_page_with_live_data(
    client: Any, fixed_clock: Any
) -> None:
    """VE-1: Eliquis regression. The full Eliquis acceptance suite passes
    against the new code and whatever `storage.json` is on `main` at the time:
    Eliquis only in the code pull request, Eliquis plus the pen after the data
    pull request. AC-5 and AC-8 of that suite are as amended in this pull
    request: `Wegovy` and `Rybelsus` replace `Ozempic` and `semaglutide`, and
    AC-8's test data keeps only the `field_entries` its records use.
    """
    eliquis_record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(eliquis_record)
    fixed_clock.set(effective_from)

    # Brand and generic lookups match eliquis-tablet with 3 null optional keys
    for query in ("ELIQUIS", "apixaban"):
        api_resp = client.get("/api/storage", params={"name": query})
        assert api_resp.status_code == 200
        body = api_resp.json()
        assert body["status"] == "found"
        _assert_version_labels_present(body)
        assert len(body["results"]) == 1
        _assert_eliquis_product_result(body["results"][0], eliquis_record)

    # Amended AC-5 unknown names return not_found
    for unknown in ("Wegovy", "Rybelsus"):
        nf_resp = client.get("/api/storage", params={"name": unknown})
        assert nf_resp.status_code == 200
        nf_body = nf_resp.json()
        assert nf_body["status"] == "not_found"
        assert nf_body["results"] == []
        assert nf_body["message"] == NOT_FOUND_API_MESSAGE
        _assert_version_labels_present(nf_body)

    # Eliquis page shows no new labels
    page_resp = client.get("/", params={"name": "Eliquis"})
    assert page_resp.status_code == 200
    visible = _parse_html(page_resp.text).visible_text
    for new_label in NEW_PAGE_LABELS:
        assert new_label not in visible


def test_VE_2_after_first_use_values_come_from_data_file_not_code(
    start_app: Any, fixed_clock: Any
) -> None:
    """VE-2: The new values come from the data file, not code. With `start_app`,
    change only the test copy's `after_first_use_temperature_range` to another
    exact excerpt of its `after_first_use_statement` (for example
    `20°C to 25°C`). The JSON and the page show the new excerpt.
    """
    data, eliquis_record, test_copy = _build_test_copy_data()
    effective_from, _ = _assert_date_preconditions(eliquis_record)
    fixed_clock.set(effective_from)

    original_range = test_copy["after_first_use_temperature_range"]
    alt_excerpt = original_range.split(" (")[0].strip()
    assert alt_excerpt != ""
    assert alt_excerpt != original_range
    assert alt_excerpt in test_copy["after_first_use_statement"]

    test_copy["after_first_use_temperature_range"] = alt_excerpt

    started = start_app(data_text=json.dumps(data))
    assert started.started is True
    assert started.client is not None

    api_resp = started.client.get("/api/storage", params={"name": "apixaban"})
    assert api_resp.status_code == 200
    results = api_resp.json()["results"]
    assert [r["product_id"] for r in results] == ["eliquis-tablet", "test-copy-a"]
    assert results[0]["after_first_use_temperature_range"] is None
    assert results[1]["after_first_use_temperature_range"] == alt_excerpt
    assert results[1]["storage_temperature_range"] == original_range

    page_resp = started.client.get("/", params={"name": "apixaban"})
    assert page_resp.status_code == 200
    visible = _parse_html(page_resp.text).visible_text
    blocks = _locate_two_result_blocks(visible)
    temp_segment = _extract_value_segment(
        blocks["block2_after_unopened"], LABEL_AFU_TEMPERATURE
    )
    assert alt_excerpt in temp_segment
    assert original_range not in temp_segment


def test_VE_3_unapproved_optional_field_entry_never_served(
    start_app: Any,
) -> None:
    """VE-3: An unapproved optional field entry is never served (AC-10). After
    that failure, `client` is `None`.
    """
    data_draft, _, _ = _build_test_copy_data()
    data_draft["field_entries"]["after_first_use_duration"]["status"] = "Draft"
    res_draft = start_app(data_text=json.dumps(data_draft))
    assert res_draft.started is False
    assert res_draft.error_code == "entry_not_approved"
    assert res_draft.client is None

    data_unverified, _, _ = _build_test_copy_data()
    data_unverified["field_entries"]["after_first_use_statement"][
        "verification"
    ] = "UNVERIFIED"
    res_unverified = start_app(data_text=json.dumps(data_unverified))
    assert res_unverified.started is False
    assert res_unverified.error_code == "entry_not_approved"
    assert res_unverified.client is None
