"""Acceptance tests for docs/specs/ozempic-pen-storage.md.

Black-box tests written strictly from the approved spec, the approved clinical
data file (read-only), and the verified golden set CSV (read-only). All tests
interact with the app only through the fixtures defined in the spec's Interface
contract: `client`, `fixed_clock`, `start_app`, and `caplog`.
"""

from __future__ import annotations

import csv
import datetime
import json
import logging
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_FILE = REPO_ROOT / "docs" / "clinical" / "data" / "storage.json"
GOLDEN_SET_FILE = (
    REPO_ROOT / "docs" / "clinical" / "golden_sets" / "ozempic-pen-storage.csv"
)
ELIQUIS_GOLDEN_SET_FILE = (
    REPO_ROOT / "docs" / "clinical" / "golden_sets" / "eliquis-storage-lookup.csv"
)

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

OPTIONAL_AFTER_FIRST_USE_KEYS = (
    "after_first_use_statement",
    "after_first_use_temperature_range",
    "after_first_use_duration",
)

DISPLAY_KEYS_15 = ELIQUIS_DISPLAY_KEYS + OPTIONAL_AFTER_FIRST_USE_KEYS

APPROVAL_KEYS = (
    "entry_status",
    "entry_verification",
    "effective_from",
    "effective_until",
    "recheck_date",
)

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
    "Code version:",
    "Clinical-data version:",
)

NOT_FOUND_API_MESSAGE = "No storage information found for this name."

AC_4_NOT_FOUND_INPUTS = (
    "Wegovy",
    "Rybelsus",
    "Ozempic tablets",
    "Ozempic pen",
    "semaglutide injection",
    "Ozempic 0.5 mg",
    "Ozempik",
    "semaglutid",
)

_CLOCK_EXPR_RE = re.compile(
    r"^([a-z0-9-]+)\.([a-z_]+)(?:\s*([+-])\s*(\d+)\s*days?)?$"
)


def _load_approved_data() -> dict[str, Any]:
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


def _load_records_by_id() -> dict[str, dict[str, Any]]:
    data = _load_approved_data()
    return {r["product_id"]: r for r in data["records"]}


def _load_record(product_id: str) -> dict[str, Any]:
    data = _load_approved_data()
    matches = [r for r in data["records"] if r["product_id"] == product_id]
    assert len(matches) == 1, (
        f"Expected exactly one record with product_id {product_id!r} in "
        "docs/clinical/data/storage.json."
    )
    return matches[0]


def _load_pen_record() -> dict[str, Any]:
    return _load_record("ozempic-pen")


def _load_eliquis_record() -> dict[str, Any]:
    return _load_record("eliquis-tablet")


def _expected_product_ids_for_name(
    name: str, data: dict[str, Any] | None = None
) -> list[str]:
    """Compute the expected matching product_ids for `name` from storage.json,
    ordered ascending by product_id (amended ozempic-pen-storage spec).
    """
    records = (data if data is not None else _load_approved_data())["records"]
    target = name.strip().casefold()
    matched = [
        r["product_id"]
        for r in records
        if r["brand_name"].casefold() == target
        or r["generic_name"].casefold() == target
    ]
    return sorted(matched)


def _find_result_by_product_id(
    results: list[dict[str, Any]], product_id: str
) -> dict[str, Any]:
    matches = [item for item in results if item.get("product_id") == product_id]
    assert len(matches) == 1, (
        f"Expected exactly one result with product_id {product_id!r}, "
        f"found {len(matches)} in {[r.get('product_id') for r in results]!r}."
    )
    return matches[0]


def _assert_date_preconditions(
    record: dict[str, Any],
) -> tuple[datetime.date, datetime.date]:
    """Check the spec's two date preconditions and fail with a message naming
    the broken precondition.
    """
    pid = record["product_id"]
    assert record["effective_until"] == "open", (
        f"Broken date precondition for {pid!r}: effective_until must be 'open', "
        f"got {record['effective_until']!r}."
    )
    effective_from = datetime.date.fromisoformat(record["effective_from"])
    recheck_date = datetime.date.fromisoformat(record["recheck_date"])
    assert recheck_date >= effective_from + datetime.timedelta(days=2), (
        f"Broken date precondition for {pid!r}: recheck_date must be at least "
        f"2 days after effective_from (effective_from={effective_from.isoformat()}, "
        f"recheck_date={recheck_date.isoformat()})."
    )
    return effective_from, recheck_date


def _extract_last_verified(record: dict[str, Any]) -> str:
    prefix = "Approved by Founder "
    verification = record["entry_verification"]
    assert verification.startswith(prefix), (
        f"Expected entry_verification to start with {prefix!r}, "
        f"got {verification!r}."
    )
    return verification[len(prefix) :]


def _assert_version_labels_present(body: dict[str, Any]) -> None:
    for key in ("code_version", "clinical_data_version"):
        assert key in body, f"Missing version field {key!r} in response."
        assert isinstance(body[key], str) and body[key].strip() != "", (
            f"Expected non-empty string for {key!r}, got {body[key]!r}."
        )


def _assert_no_stack_trace(text: str) -> None:
    assert "Traceback" not in text, "Response must not contain a stack trace."
    assert 'File "' not in text, "Response must not expose source file paths."


def _assert_product_matches_record(
    product: dict[str, Any], record: dict[str, Any]
) -> None:
    """Assert ProductResult has exact 15 display keys + freshness, matching
    the approved record (with absent optional keys mapped to JSON null), and
    no approval keys at the top level.
    """
    assert set(product.keys()) == set(DISPLAY_KEYS_15) | {"freshness"}, (
        f"Unexpected keys in ProductResult: {sorted(product.keys())!r}."
    )
    for key in ELIQUIS_DISPLAY_KEYS:
        assert product[key] == record[key], (
            f"Display key {key!r} mismatch: expected {record[key]!r}, "
            f"got {product[key]!r}."
        )
    for key in OPTIONAL_AFTER_FIRST_USE_KEYS:
        expected = record.get(key, None)
        assert product[key] == expected, (
            f"Optional key {key!r} mismatch: expected {expected!r}, "
            f"got {product[key]!r}."
        )
    for key in APPROVAL_KEYS:
        assert key not in product, (
            f"Approval key {key!r} must not appear at top level of ProductResult."
        )
    assert isinstance(product["freshness"], dict)


def _assert_not_found_api_response(resp: Any, expected_query: str) -> None:
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("application/json")
    body = resp.json()
    assert body["status"] == "not_found"
    assert body["results"] == []
    assert body["message"] == NOT_FOUND_API_MESSAGE
    assert body["error"] is None
    assert body["query"] == expected_query
    _assert_version_labels_present(body)


@dataclass
class _ResultBlock:
    product_id: str | None
    text_parts: list[str] = field(default_factory=list)
    links: list[dict[str, Any]] = field(default_factory=list)

    @property
    def visible_text(self) -> str:
        return " ".join("".join(self.text_parts).split())


class _PageParser(HTMLParser):
    """Minimal standard-library HTML parser for black-box page assertions."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._ignored_depth = 0
        self.text_parts: list[str] = []
        self.links: list[dict[str, Any]] = []
        self._current_link: dict[str, Any] | None = None
        self.tags: list[tuple[str, dict[str, str | None]]] = []
        self.result_blocks: list[_ResultBlock] = []
        self._section_stack: list[_ResultBlock | None] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_lower = tag.lower()
        attr_map = {k.lower(): v for k, v in attrs}
        self.tags.append((tag_lower, attr_map))

        if tag_lower == "section":
            if "data-product-id" in attr_map:
                block = _ResultBlock(product_id=attr_map.get("data-product-id"))
                self.result_blocks.append(block)
                self._section_stack.append(block)
            else:
                self._section_stack.append(None)

        if tag_lower in ("script", "style"):
            self._ignored_depth += 1
            return

        if tag_lower == "a":
            link_obj: dict[str, Any] = {
                "href": attr_map.get("href"),
                "text_parts": [],
            }
            self._current_link = link_obj
            self.links.append(link_obj)
            for block in self._section_stack:
                if block is not None:
                    block.links.append(link_obj)

    def handle_endtag(self, tag: str) -> None:
        tag_lower = tag.lower()
        if tag_lower in ("script", "style") and self._ignored_depth > 0:
            self._ignored_depth -= 1
        elif tag_lower == "a":
            self._current_link = None
        if tag_lower == "section" and self._section_stack:
            self._section_stack.pop()

    def handle_data(self, data: str) -> None:
        if self._ignored_depth > 0:
            return
        self.text_parts.append(data)
        if self._current_link is not None:
            self._current_link["text_parts"].append(data)
        for block in self._section_stack:
            if block is not None:
                block.text_parts.append(data)

    @property
    def visible_text(self) -> str:
        return " ".join("".join(self.text_parts).split())


def _parse_html(html_body: str) -> _PageParser:
    parser = _PageParser()
    parser.feed(html_body)
    parser.close()
    return parser


def _find_product_block(parsed: _PageParser, product_id: str) -> _ResultBlock:
    matches = [b for b in parsed.result_blocks if b.product_id == product_id]
    assert len(matches) == 1, (
        f"Expected exactly one <section data-product-id={product_id!r}> on page, "
        f"found {len(matches)} (blocks: {[b.product_id for b in parsed.result_blocks]!r})."
    )
    return matches[0]


def _extract_value_segment(text: str, label: str) -> str:
    """Return text immediately after `label` up to the next known block label."""
    assert label in text, f"Expected label {label!r} on page."
    after = text.split(label, 1)[1]
    cut = len(after)
    for other in ALL_BLOCK_LABELS:
        if other == label:
            continue
        pos = after.find(other)
        if pos != -1 and pos < cut:
            cut = pos
    return after[:cut].strip()


def _load_golden_set_params() -> list[Any]:
    """Load verified golden-set rows dynamically from CSV.

    Rows with an empty `verified_by` column are skipped per TEST_AUTHOR.md.
    """
    params: list[Any] = []
    with GOLDEN_SET_FILE.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            if not row.get("verified_by", "").strip():
                continue
            params.append(pytest.param(row, id=row["scenario_id"]))
    assert len(params) > 0, (
        f"No verified rows found in {GOLDEN_SET_FILE.name}."
    )
    return params


def _resolve_golden_clock(
    clock_expr: str,
    records_by_id: dict[str, dict[str, Any]],
    pen_current_date: datetime.date,
) -> datetime.date:
    """Resolve a golden-set `clock` expression to a concrete `datetime.date`.

    Supports `-` (use pen current date) and `<product_id>.<date_field>` with an
    optional `+ N day(s)` or `- N day(s)` offset.
    """
    cleaned = clock_expr.strip()
    if cleaned == "-":
        return pen_current_date

    match = _CLOCK_EXPR_RE.match(cleaned)
    assert match is not None, (
        f"Unrecognized golden-set clock expression: {clock_expr!r}."
    )
    product_id, field_name, sign, offset_str = match.groups()
    assert product_id in records_by_id, (
        f"Clock expression {clock_expr!r} references unknown product_id "
        f"{product_id!r}."
    )
    record = records_by_id[product_id]
    _assert_date_preconditions(record)
    assert field_name in record, (
        f"Clock expression {clock_expr!r} references unknown field "
        f"{field_name!r} on {product_id!r}."
    )
    base_date = datetime.date.fromisoformat(record[field_name])
    if sign is not None and offset_str is not None:
        delta = datetime.timedelta(days=int(offset_str))
        return base_date + delta if sign == "+" else base_date - delta
    return base_date


# ---------------------------------------------------------------------------
# Matching (AC-1 through AC-5)
# ---------------------------------------------------------------------------


def test_AC_1_exact_brand_name_returns_ozempic_pen(
    client: Any, fixed_clock: Any
) -> None:
    """AC-1 (amended 2026-12-22): When `name=OZEMPIC`:
    - HTTP 200, `status` `"found"`;
    - the `product_id`s of `results`, in order, equal the expected results
      for `OZEMPIC`, which include `ozempic-pen`;
    - each of the pen's result's 15 display keys equals the pen record's
      value exactly (JSON `null` stays `null`);
    - no approval key appears at the top level of any result.
    """
    pen_record = _load_pen_record()
    effective_from, _ = _assert_date_preconditions(pen_record)
    fixed_clock.set(effective_from)

    expected_ids = _expected_product_ids_for_name("OZEMPIC")
    assert "ozempic-pen" in expected_ids

    resp = client.get("/api/storage", params={"name": "OZEMPIC"})
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("application/json")

    body = resp.json()
    assert body["status"] == "found"
    assert body["query"] == "OZEMPIC"
    assert body["message"] is None
    assert body["error"] is None
    _assert_version_labels_present(body)

    assert [r["product_id"] for r in body["results"]] == expected_ids
    for item in body["results"]:
        for key in APPROVAL_KEYS:
            assert key not in item, (
                f"Approval key {key!r} must not appear at top level of ProductResult."
            )

    product = _find_result_by_product_id(body["results"], "ozempic-pen")
    _assert_product_matches_record(product, pen_record)


def test_AC_2_generic_name_identical_to_ac1_except_query(
    client: Any, fixed_clock: Any
) -> None:
    """AC-2: When `name=semaglutide`, the response is identical to AC-1's
    except for `query`.
    """
    pen_record = _load_pen_record()
    effective_from, _ = _assert_date_preconditions(pen_record)
    fixed_clock.set(effective_from)

    brand_resp = client.get("/api/storage", params={"name": "OZEMPIC"})
    generic_resp = client.get("/api/storage", params={"name": "semaglutide"})

    assert brand_resp.status_code == 200
    assert generic_resp.status_code == 200
    assert generic_resp.headers["content-type"].startswith("application/json")

    brand_body = brand_resp.json()
    generic_body = generic_resp.json()

    assert generic_body["query"] == "semaglutide"
    _assert_version_labels_present(generic_body)

    brand_without_query = {k: v for k, v in brand_body.items() if k != "query"}
    generic_without_query = {k: v for k, v in generic_body.items() if k != "query"}
    assert generic_without_query == brand_without_query


@pytest.mark.parametrize(
    "raw_name",
    [
        "Ozempic",
        "ozempic",
        "SEMAGLUTIDE",
        "  Ozempic  ",
        "\tsemaglutide\n",
    ],
)
def test_AC_3_case_and_surrounding_whitespace_ignored(
    client: Any, fixed_clock: Any, raw_name: str
) -> None:
    """AC-3 (amended 2026-12-22): Case and surrounding whitespace are ignored.
    Each of these gives the AC-1 response except for `query`, and the pen's
    result equals the pen record's 15 display keys:
    - `Ozempic`, `ozempic`, `SEMAGLUTIDE`;
    - `"  Ozempic  "`, `"\tsemaglutide\n"`.
    """
    pen_record = _load_pen_record()
    effective_from, _ = _assert_date_preconditions(pen_record)
    fixed_clock.set(effective_from)

    baseline_body = client.get("/api/storage", params={"name": "OZEMPIC"}).json()
    expected_ids = _expected_product_ids_for_name(raw_name)
    assert "ozempic-pen" in expected_ids

    resp = client.get("/api/storage", params={"name": raw_name})
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("application/json")

    body = resp.json()
    assert body["query"] == raw_name.strip()
    _assert_version_labels_present(body)

    baseline_without_query = {k: v for k, v in baseline_body.items() if k != "query"}
    body_without_query = {k: v for k, v in body.items() if k != "query"}
    assert body_without_query == baseline_without_query
    assert [r["product_id"] for r in body["results"]] == expected_ids
    pen_result = _find_result_by_product_id(body["results"], "ozempic-pen")
    _assert_product_matches_record(pen_result, pen_record)


@pytest.mark.parametrize("raw_name", AC_4_NOT_FOUND_INPUTS)
def test_AC_4_excluded_partial_and_misspelled_names_not_found(
    client: Any, fixed_clock: Any, raw_name: str
) -> None:
    """AC-4: Each of these returns the Eliquis spec's AC-4 `not_found`
    response:
    - `Wegovy` (same generic name, not in the data);
    - `Rybelsus` (on the Ozempic tablets label, not in the data);
    - `Ozempic tablets`, `Ozempic pen`, `semaglutide injection`,
      `Ozempic 0.5 mg` (full-name matching only);
    - `Ozempik`, `semaglutid` (no fuzzy matching).
    """
    pen_record = _load_pen_record()
    effective_from, _ = _assert_date_preconditions(pen_record)
    fixed_clock.set(effective_from)

    resp = client.get("/api/storage", params={"name": raw_name})
    _assert_not_found_api_response(resp, expected_query=raw_name.strip())


def test_AC_5_no_cross_matching_between_eliquis_and_ozempic(
    client: Any, fixed_clock: Any
) -> None:
    """AC-5 (amended 2026-12-22): No cross-matching:
    - `ELIQUIS` and `apixaban` each return exactly one result,
      `eliquis-tablet`;
    - `OZEMPIC` and `semaglutide` each return their expected results, which
      include `ozempic-pen` and never `eliquis-tablet`.
    """
    pen_record = _load_pen_record()
    eliquis_record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(pen_record)
    fixed_clock.set(effective_from)

    for query in ("ELIQUIS", "apixaban"):
        resp = client.get("/api/storage", params={"name": query})
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "found"
        _assert_version_labels_present(body)
        assert [r["product_id"] for r in body["results"]] == ["eliquis-tablet"]
        _assert_product_matches_record(body["results"][0], eliquis_record)

    for query in ("OZEMPIC", "semaglutide"):
        expected_ids = _expected_product_ids_for_name(query)
        assert "ozempic-pen" in expected_ids
        assert "eliquis-tablet" not in expected_ids

        resp = client.get("/api/storage", params={"name": query})
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "found"
        _assert_version_labels_present(body)
        product_ids = [r["product_id"] for r in body["results"]]
        assert "eliquis-tablet" not in product_ids
        assert product_ids == expected_ids
        pen_result = _find_result_by_product_id(body["results"], "ozempic-pen")
        _assert_product_matches_record(pen_result, pen_record)


# ---------------------------------------------------------------------------
# What the answer shows (AC-6 and AC-7)
# ---------------------------------------------------------------------------


def test_AC_6_page_shows_pen_before_and_after_first_use_and_omits_null_labels(
    client: Any, fixed_clock: Any
) -> None:
    """AC-6 (amended 2026-12-22: every check below is made inside the pen's
    block only, so another product's block on the same page cannot affect it):
    Page. For `GET /?name=Ozempic`, the pen's result block shows:
    - its `brand_name`, `generic_name`, and `dosage_form`;
    - `Storage statement:` followed by its `storage_statement`;
    - `Temperature:` followed by its `storage_temperature_range`;
    - `Freezing:` followed by its `do_not_freeze`;
    - `Storage after first use:`, `Temperature after first use:`, and
      `Storage period after first use:`, each followed by its value;
    - `Source:` with a link whose `href` is its `label_url`, and its
      `label_version`.

    For each of `storage_excursion`, `protect_from_light`, and
    `protect_from_moisture` that is `null`, its label (`Excursions:`,
    `Light:`, `Moisture:`) does not appear in the block.
    """
    pen_record = _load_pen_record()
    effective_from, _ = _assert_date_preconditions(pen_record)
    fixed_clock.set(effective_from)

    resp = client.get("/", params={"name": "Ozempic"})
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/html")

    parsed = _parse_html(resp.text)
    pen_block = _find_product_block(parsed, "ozempic-pen")
    block_text = pen_block.visible_text

    # Product identification inside the pen's block
    assert pen_record["brand_name"] in block_text
    assert pen_record["generic_name"] in block_text
    assert pen_record["dosage_form"] in block_text

    # Before first use inside the pen's block
    assert pen_record["storage_statement"] in _extract_value_segment(
        block_text, "Storage statement:"
    )
    assert pen_record["storage_temperature_range"] in _extract_value_segment(
        block_text, "Temperature:"
    )
    assert pen_record["do_not_freeze"] is not None, (
        "Expected pen record do_not_freeze to be non-null."
    )
    assert pen_record["do_not_freeze"] in _extract_value_segment(
        block_text, "Freezing:"
    )

    # After first use inside the pen's block
    assert pen_record["after_first_use_statement"] is not None
    assert pen_record["after_first_use_temperature_range"] is not None
    assert pen_record["after_first_use_duration"] is not None

    assert pen_record["after_first_use_statement"] in _extract_value_segment(
        block_text, LABEL_AFU_STATEMENT
    )
    assert (
        pen_record["after_first_use_temperature_range"]
        in _extract_value_segment(block_text, LABEL_AFU_TEMPERATURE)
    )
    assert pen_record["after_first_use_duration"] in _extract_value_segment(
        block_text, LABEL_AFU_DURATION
    )

    # After-first-use labels appear after Storage statement / Temperature and
    # before Source inside the pen's block (per companion spec contract).
    pos_stmt = block_text.index("Storage statement:")
    pos_temp = block_text.index("Temperature:")
    pos_src = block_text.index("Source:")
    for afu_label in NEW_PAGE_LABELS:
        pos_afu = block_text.index(afu_label)
        assert pos_stmt < pos_afu < pos_src, (
            f"Expected {afu_label!r} between 'Storage statement:' and 'Source:'."
        )
        assert pos_temp < pos_afu < pos_src, (
            f"Expected {afu_label!r} between 'Temperature:' and 'Source:'."
        )

    # Source link and label version inside the pen's block
    block_hrefs = [link["href"] for link in pen_block.links]
    assert pen_record["label_url"] in block_hrefs
    assert pen_record["label_version"] in _extract_value_segment(
        block_text, "Source:"
    )

    # Null fields omit their labels inside the pen's block
    for key, label in (
        ("storage_excursion", "Excursions:"),
        ("protect_from_light", "Light:"),
        ("protect_from_moisture", "Moisture:"),
    ):
        if pen_record[key] is None:
            assert label not in block_text, (
                f"Label {label!r} must not appear in pen block when {key!r} is null."
            )
        else:
            assert pen_record[key] in _extract_value_segment(block_text, label)

    # Version labels shown on page and no stale warning inside pen block on current date
    assert "Code version:" in parsed.visible_text
    assert "Clinical-data version:" in parsed.visible_text
    assert "Not re-verified since" not in block_text


def test_AC_7_json_after_first_use_copied_unchanged_and_non_null(
    client: Any, fixed_clock: Any
) -> None:
    """AC-7 (amended 2026-12-22): The JSON is copied unchanged. The pen's
    result's `after_first_use_statement`, `after_first_use_temperature_range`,
    and `after_first_use_duration` equal the pen record's values, and none of
    the three is `null`.
    """
    pen_record = _load_pen_record()
    effective_from, _ = _assert_date_preconditions(pen_record)
    fixed_clock.set(effective_from)

    resp = client.get("/api/storage", params={"name": "OZEMPIC"})
    assert resp.status_code == 200
    body = resp.json()
    _assert_version_labels_present(body)
    assert body["status"] == "found"

    product = _find_result_by_product_id(body["results"], "ozempic-pen")
    for key in OPTIONAL_AFTER_FIRST_USE_KEYS:
        assert pen_record[key] is not None, (
            f"Expected pen record {key!r} in storage.json to be non-null."
        )
        assert product[key] is not None, (
            f"Expected JSON {key!r} to be non-null for ozempic-pen."
        )
        assert product[key] == pen_record[key], (
            f"JSON {key!r} does not match storage.json byte for byte."
        )

    assert (
        product["after_first_use_temperature_range"]
        in product["after_first_use_statement"]
    )
    assert (
        product["after_first_use_duration"]
        in product["after_first_use_statement"]
    )


# ---------------------------------------------------------------------------
# Freshness: warn, never withhold (AC-8 through AC-10)
# ---------------------------------------------------------------------------


def test_AC_8_current_date_freshness(client: Any, fixed_clock: Any) -> None:
    """AC-8 (amended 2026-12-22): At the pen current date, the pen's result's
    `freshness` is:
    - `status` `"current"`, `reasons` `[]`, `warning` `null`;
    - `last_verified`: the date in the pen record's `entry_verification`;
    - `recheck_due`, `effective_from`, `effective_until`: the pen record's
      values.
    """
    pen_record = _load_pen_record()
    effective_from, _ = _assert_date_preconditions(pen_record)
    fixed_clock.set(effective_from)

    resp = client.get("/api/storage", params={"name": "OZEMPIC"})
    assert resp.status_code == 200
    body = resp.json()
    _assert_version_labels_present(body)

    product = _find_result_by_product_id(body["results"], "ozempic-pen")
    assert product["freshness"] == {
        "status": "current",
        "reasons": [],
        "warning": None,
        "last_verified": _extract_last_verified(pen_record),
        "recheck_due": pen_record["recheck_date"],
        "effective_from": pen_record["effective_from"],
        "effective_until": pen_record["effective_until"],
    }


def test_AC_9_past_recheck_date_warns_without_withholding(
    client: Any, fixed_clock: Any
) -> None:
    """AC-9 (amended 2026-12-22): With `fixed_clock` set to the pen record's
    `recheck_date` plus 1 day:
    - `status` is `"not_reverified"`, `reasons` `["past_recheck_date"]`;
    - `warning` is `"Not re-verified since <last_verified>."`;
    - all 15 display keys are still returned;
    - the page shows the warning inside the pen's block.

    With the clock set **on** `recheck_date`, `status` is `"current"`, and
    the pen's block shows no `Not re-verified since` text.
    """
    pen_record = _load_pen_record()
    _, recheck_date = _assert_date_preconditions(pen_record)
    last_verified = _extract_last_verified(pen_record)
    expected_warning = f"Not re-verified since {last_verified}."

    fixed_clock.set(recheck_date + datetime.timedelta(days=1))

    api_resp = client.get("/api/storage", params={"name": "OZEMPIC"})
    assert api_resp.status_code == 200
    body = api_resp.json()
    _assert_version_labels_present(body)
    assert body["status"] == "found"

    product = _find_result_by_product_id(body["results"], "ozempic-pen")
    _assert_product_matches_record(product, pen_record)
    assert product["freshness"] == {
        "status": "not_reverified",
        "reasons": ["past_recheck_date"],
        "warning": expected_warning,
        "last_verified": last_verified,
        "recheck_due": pen_record["recheck_date"],
        "effective_from": pen_record["effective_from"],
        "effective_until": pen_record["effective_until"],
    }

    page_resp = client.get("/", params={"name": "Ozempic"})
    assert page_resp.status_code == 200
    assert page_resp.headers["content-type"].startswith("text/html")
    parsed = _parse_html(page_resp.text)
    pen_block = _find_product_block(parsed, "ozempic-pen")
    block_text = pen_block.visible_text

    assert expected_warning in block_text
    assert pen_record["brand_name"] in block_text
    assert pen_record["storage_statement"] in _extract_value_segment(
        block_text, "Storage statement:"
    )
    assert pen_record["after_first_use_statement"] in _extract_value_segment(
        block_text, LABEL_AFU_STATEMENT
    )
    assert pen_record["after_first_use_duration"] in _extract_value_segment(
        block_text, LABEL_AFU_DURATION
    )


def test_AC_9_on_recheck_date_boundary_is_current(
    client: Any, fixed_clock: Any
) -> None:
    """AC-9 (boundary, amended 2026-12-22): With the clock set **on**
    `recheck_date`, `status` is `"current"`, and the pen's block shows no
    `Not re-verified since` text.
    """
    pen_record = _load_pen_record()
    _, recheck_date = _assert_date_preconditions(pen_record)

    fixed_clock.set(recheck_date)

    api_resp = client.get("/api/storage", params={"name": "OZEMPIC"})
    assert api_resp.status_code == 200
    body = api_resp.json()
    _assert_version_labels_present(body)

    product = _find_result_by_product_id(body["results"], "ozempic-pen")
    _assert_product_matches_record(product, pen_record)
    assert product["freshness"]["status"] == "current"
    assert product["freshness"]["reasons"] == []
    assert product["freshness"]["warning"] is None

    page_resp = client.get("/", params={"name": "Ozempic"})
    assert page_resp.status_code == 200
    pen_block = _find_product_block(_parse_html(page_resp.text), "ozempic-pen")
    assert "Not re-verified since" not in pen_block.visible_text


def test_AC_10_before_effective_from_warns_without_withholding(
    client: Any, fixed_clock: Any
) -> None:
    """AC-10 (amended 2026-12-22): With `fixed_clock` set to the pen record's
    `effective_from` minus 1 day: `status` `"not_reverified"`, `reasons`
    `["before_effective_from"]`, and all 15 display keys still returned.
    """
    pen_record = _load_pen_record()
    effective_from, _ = _assert_date_preconditions(pen_record)
    last_verified = _extract_last_verified(pen_record)
    expected_warning = f"Not re-verified since {last_verified}."

    fixed_clock.set(effective_from - datetime.timedelta(days=1))

    api_resp = client.get("/api/storage", params={"name": "OZEMPIC"})
    assert api_resp.status_code == 200
    body = api_resp.json()
    _assert_version_labels_present(body)
    assert body["status"] == "found"

    product = _find_result_by_product_id(body["results"], "ozempic-pen")
    _assert_product_matches_record(product, pen_record)
    assert product["freshness"]["status"] == "not_reverified"
    assert product["freshness"]["reasons"] == ["before_effective_from"]
    assert product["freshness"]["warning"] == expected_warning

    page_resp = client.get("/", params={"name": "Ozempic"})
    assert page_resp.status_code == 200
    pen_block = _find_product_block(_parse_html(page_resp.text), "ozempic-pen")
    block_text = pen_block.visible_text
    assert expected_warning in block_text
    assert pen_record["after_first_use_statement"] in _extract_value_segment(
        block_text, LABEL_AFU_STATEMENT
    )


# ---------------------------------------------------------------------------
# Traceability and start-up (AC-11 and AC-12)
# ---------------------------------------------------------------------------


def test_AC_11_lookup_writes_one_log_record_with_versions_and_without_search_term(
    client: Any, fixed_clock: Any, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-11 (amended 2026-12-22): `name=OZEMPIC` writes one `storage_lookup`
    log record, with `outcome` `"found"`, `product_ids` equal to the expected
    results for `OZEMPIC`, `not_reverified_product_ids` equal to the
    `product_id`s of the results whose `freshness.status` is `not_reverified`
    in the same response, and both version labels. At the pen current date
    `ozempic-pen` is not in `not_reverified_product_ids`; at the pen's
    `recheck_date` + 1 day it is. The search term is not logged.
    """
    pen_record = _load_pen_record()
    effective_from, recheck_date = _assert_date_preconditions(pen_record)
    fixed_clock.set(effective_from)

    expected_ids = _expected_product_ids_for_name("OZEMPIC")
    assert "ozempic-pen" in expected_ids

    with caplog.at_level(logging.INFO, logger="storage_lookup"):
        caplog.clear()
        resp = client.get("/api/storage", params={"name": "OZEMPIC"})

    assert resp.status_code == 200
    body = resp.json()
    _assert_version_labels_present(body)
    expected_not_reverified = [
        r["product_id"]
        for r in body["results"]
        if r["freshness"]["status"] == "not_reverified"
    ]
    assert "ozempic-pen" not in expected_not_reverified

    lookup_records = [r for r in caplog.records if r.name == "storage_lookup"]
    assert len(lookup_records) == 1, (
        f"Expected exactly 1 storage_lookup log record, found {len(lookup_records)}."
    )
    assert lookup_records[0].levelno == logging.INFO

    raw_message = lookup_records[0].getMessage()
    assert "OZEMPIC" not in raw_message
    payload = json.loads(raw_message)
    assert set(payload.keys()) == {
        "event",
        "route",
        "outcome",
        "product_ids",
        "not_reverified_product_ids",
        "code_version",
        "clinical_data_version",
    }
    assert payload["event"] == "storage_lookup"
    assert payload["route"] == "api"
    assert payload["outcome"] == "found"
    assert payload["product_ids"] == expected_ids
    assert payload["not_reverified_product_ids"] == expected_not_reverified
    assert "ozempic-pen" not in payload["not_reverified_product_ids"]
    assert payload["code_version"] == body["code_version"]
    assert payload["clinical_data_version"] == body["clinical_data_version"]

    # Confirm search terms (both matching and non-matching) never appear in logs
    matching_probe = "  OzEmPiC  "
    non_matching_probe = "zz-ozempic-sentinel-7Q"
    with caplog.at_level(logging.DEBUG):
        caplog.clear()
        client.get("/api/storage", params={"name": matching_probe})
        client.get("/", params={"name": matching_probe})
        client.get("/api/storage", params={"name": non_matching_probe})
        client.get("/", params={"name": non_matching_probe})
    for rec in caplog.records:
        msg = rec.getMessage()
        assert "OzEmPiC" not in msg
        assert non_matching_probe not in msg

    # Confirm stale lookup records ozempic-pen in not_reverified_product_ids
    fixed_clock.set(recheck_date + datetime.timedelta(days=1))
    with caplog.at_level(logging.INFO, logger="storage_lookup"):
        caplog.clear()
        stale_resp = client.get("/api/storage", params={"name": "OZEMPIC"})
    assert stale_resp.status_code == 200
    stale_body = stale_resp.json()
    expected_stale_not_reverified = [
        r["product_id"]
        for r in stale_body["results"]
        if r["freshness"]["status"] == "not_reverified"
    ]
    assert "ozempic-pen" in expected_stale_not_reverified

    stale_records = [r for r in caplog.records if r.name == "storage_lookup"]
    assert len(stale_records) == 1
    stale_payload = json.loads(stale_records[0].getMessage())
    assert stale_payload["product_ids"] == expected_ids
    assert stale_payload["not_reverified_product_ids"] == expected_stale_not_reverified
    assert "ozempic-pen" in stale_payload["not_reverified_product_ids"]


def test_AC_12_unmodified_data_starts_and_unapproved_pen_refuses_start(
    start_app: Any, fixed_clock: Any
) -> None:
    """AC-12: With the unmodified data file, `start_app()` starts. If the pen
    record's `entry_status` is changed to `Draft`, start-up fails with
    `entry_not_approved` (fail closed for this record too).
    """
    pen_record = _load_pen_record()
    effective_from, _ = _assert_date_preconditions(pen_record)
    fixed_clock.set(effective_from)

    # Unmodified approved data file starts and serves ozempic-pen
    started = start_app()
    assert started.started is True
    assert started.client is not None
    assert started.error_code is None

    resp = started.client.get("/api/storage", params={"name": "OZEMPIC"})
    assert resp.status_code == 200
    assert resp.json()["results"][0]["product_id"] == "ozempic-pen"

    # Pen record set to Draft (and other non-Approved states) fails closed
    for field, bad_value in (
        ("entry_status", "Draft"),
        ("entry_status", "Expired"),
        ("entry_status", "Replaced"),
        ("entry_verification", "UNVERIFIED"),
    ):
        mutated = _load_approved_data()
        mutated_pen = next(
            r for r in mutated["records"] if r["product_id"] == "ozempic-pen"
        )
        mutated_pen[field] = bad_value

        failed = start_app(data_text=json.dumps(mutated))
        assert failed.started is False, (
            f"Expected start-up failure when ozempic-pen {field}={bad_value!r}."
        )
        assert failed.client is None
        assert failed.error_code == "entry_not_approved"


# ---------------------------------------------------------------------------
# Golden set (AC-13)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("row", _load_golden_set_params())
def test_AC_13_golden_set_ozempic_pen_storage(
    client: Any, fixed_clock: Any, row: dict[str, str]
) -> None:
    """AC-13: Every verified row of
    `docs/clinical/golden_sets/ozempic-pen-storage.csv` gives its expected HTTP
    status, `status`, and product ids, in order, at that row's `clock`. Where
    the row gives them:
    - `expected_freshness_status`: equals `results[0].freshness.status`;
    - `expected_after_first_use`: `present` means the 3 optional keys equal
      the record's values and the statement is not `null`; `null` means all 3
      are `null`.

    Clock values name a record and a date field, with an optional `+1 day` or
    `-1 day`, for example `ozempic-pen.recheck_date + 1 day`. The empty value
    `-` means the clock doesn't matter (not-found or invalid rows). The test
    sets the pen current date for those rows.
    """
    records_by_id = _load_records_by_id()
    pen_record = records_by_id["ozempic-pen"]
    pen_current_date, _ = _assert_date_preconditions(pen_record)

    target_date = _resolve_golden_clock(
        row["clock"], records_by_id, pen_current_date
    )
    fixed_clock.set(target_date)

    resp = client.get("/api/storage", params={"name": row["input_name"]})
    scenario_id = row["scenario_id"]
    assert resp.status_code == int(row["expected_http_status"]), (
        f"{scenario_id}: expected HTTP {row['expected_http_status']}, "
        f"got {resp.status_code}."
    )

    body = resp.json()
    _assert_version_labels_present(body)
    assert body["status"] == row["expected_status"], (
        f"{scenario_id}: expected status {row['expected_status']!r}, "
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
        f"{scenario_id}: expected product_ids {expected_ids!r}, "
        f"got {actual_ids!r}."
    )

    expected_freshness = row.get("expected_freshness_status", "").strip()
    expected_afu = row.get("expected_after_first_use", "").strip()

    if row["expected_status"] == "found":
        assert body["message"] is None
        assert body["error"] is None
        assert len(body["results"]) >= 1
        for item in body["results"]:
            _assert_product_matches_record(item, records_by_id[item["product_id"]])

        first = body["results"][0]
        first_record = records_by_id[first["product_id"]]

        if expected_freshness:
            assert first["freshness"]["status"] == expected_freshness, (
                f"{scenario_id}: expected freshness status "
                f"{expected_freshness!r}, got {first['freshness']['status']!r}."
            )

        if expected_afu:
            if expected_afu == "present":
                assert first["after_first_use_statement"] is not None, (
                    f"{scenario_id}: expected non-null after_first_use_statement."
                )
                for key in OPTIONAL_AFTER_FIRST_USE_KEYS:
                    assert key in first_record, (
                        f"{scenario_id}: record {first['product_id']!r} missing "
                        f"{key!r}."
                    )
                    assert first[key] == first_record[key], (
                        f"{scenario_id}: {key!r} mismatch."
                    )
            elif expected_afu == "null":
                for key in OPTIONAL_AFTER_FIRST_USE_KEYS:
                    assert first[key] is None, (
                        f"{scenario_id}: expected {key!r} to be null, "
                        f"got {first[key]!r}."
                    )
            else:
                pytest.fail(
                    f"{scenario_id}: unexpected expected_after_first_use "
                    f"value {expected_afu!r}."
                )
    elif row["expected_status"] == "not_found":
        assert body["results"] == []
        assert body["error"] is None
        assert body["message"] == NOT_FOUND_API_MESSAGE
    elif row["expected_status"] == "invalid_input":
        assert body["results"] == []
        assert body["query"] is None
        assert body["error"] is not None
        _assert_no_stack_trace(resp.text)
    else:
        pytest.fail(
            f"{scenario_id}: unexpected expected_status "
            f"{row['expected_status']!r}."
        )


# ---------------------------------------------------------------------------
# Verification expectations (VE-1 through VE-3)
# ---------------------------------------------------------------------------


def test_VE_1_wrong_product_never_shown(
    client: Any, fixed_clock: Any
) -> None:
    """VE-1 (amended 2026-12-22): Wrong product never shown. Every AC-4 name
    returns `not_found`, and every AC-5 search returns exactly its expected
    results (Eliquis names only `eliquis-tablet`; Ozempic names never
    `eliquis-tablet`).
    """
    pen_record = _load_pen_record()
    eliquis_record = _load_eliquis_record()
    pen_current_date, _ = _assert_date_preconditions(pen_record)
    fixed_clock.set(pen_current_date)

    # Every AC-4 name returns not_found on API and shows no product storage on page
    for name in AC_4_NOT_FOUND_INPUTS:
        api_resp = client.get("/api/storage", params={"name": name})
        _assert_not_found_api_response(api_resp, expected_query=name.strip())

        page_resp = client.get("/", params={"name": name})
        assert page_resp.status_code == 200
        visible = _parse_html(page_resp.text).visible_text
        assert f'No storage information found for "{name.strip()}".' in visible
        assert pen_record["storage_statement"] not in visible
        assert eliquis_record["storage_statement"] not in visible

    # Every AC-5 search returns exactly its expected results (no cross-matching)
    for query in ("ELIQUIS", "apixaban"):
        resp = client.get("/api/storage", params={"name": query})
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "found"
        _assert_version_labels_present(body)
        actual_ids = [r["product_id"] for r in body["results"]]
        assert actual_ids == ["eliquis-tablet"]
        assert "ozempic-pen" not in actual_ids

    for query in ("OZEMPIC", "semaglutide"):
        expected_ids = _expected_product_ids_for_name(query)
        assert "ozempic-pen" in expected_ids
        assert "eliquis-tablet" not in expected_ids

        resp = client.get("/api/storage", params={"name": query})
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "found"
        _assert_version_labels_present(body)
        actual_ids = [r["product_id"] for r in body["results"]]
        assert actual_ids == expected_ids
        assert "eliquis-tablet" not in actual_ids

    # Public / no PHI safety check: invalid and malicious inputs are rejected
    # safely without crashes, raw markup, or stack traces
    malicious = "<script>alert(1)</script>"
    mal_api = client.get("/api/storage", params={"name": malicious})
    _assert_not_found_api_response(mal_api, expected_query=malicious)
    _assert_no_stack_trace(mal_api.text)

    mal_page = client.get("/", params={"name": malicious})
    assert mal_page.status_code == 200
    assert malicious not in mal_page.text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in mal_page.text
    _assert_no_stack_trace(mal_page.text)

    for bad_params in ({}, {"name": ""}, {"name": "a" * 101}):
        err_resp = client.get("/api/storage", params=bad_params)
        assert err_resp.status_code == 400
        assert err_resp.json()["status"] == "invalid_input"
        _assert_no_stack_trace(err_resp.text)


def test_VE_2_pen_values_come_from_data_file_not_code(
    start_app: Any, fixed_clock: Any
) -> None:
    """VE-2 (amended 2026-12-22): Values come from the data file. With
    `start_app`, replace the pen record's `after_first_use_duration` with
    another exact excerpt of its `after_first_use_statement` (for example
    `15°C to 30°C`). The pen's result and the pen's block show the new
    excerpt.
    """
    data = _load_approved_data()
    pen_record = next(
        r for r in data["records"] if r["product_id"] == "ozempic-pen"
    )
    effective_from, _ = _assert_date_preconditions(pen_record)
    fixed_clock.set(effective_from)

    original_duration = pen_record["after_first_use_duration"]
    alt_excerpt = pen_record["after_first_use_temperature_range"]
    assert original_duration is not None
    assert alt_excerpt is not None
    assert alt_excerpt != original_duration
    assert original_duration not in alt_excerpt
    assert alt_excerpt in pen_record["after_first_use_statement"]

    pen_record["after_first_use_duration"] = alt_excerpt

    started = start_app(data_text=json.dumps(data))
    assert started.started is True
    assert started.client is not None
    assert started.error_code is None

    api_resp = started.client.get("/api/storage", params={"name": "OZEMPIC"})
    assert api_resp.status_code == 200
    api_body = api_resp.json()
    _assert_version_labels_present(api_body)
    pen_result = _find_result_by_product_id(api_body["results"], "ozempic-pen")
    assert pen_result["after_first_use_duration"] == alt_excerpt

    page_resp = started.client.get("/", params={"name": "Ozempic"})
    assert page_resp.status_code == 200
    pen_block = _find_product_block(_parse_html(page_resp.text), "ozempic-pen")
    duration_segment = _extract_value_segment(
        pen_block.visible_text, LABEL_AFU_DURATION
    )
    assert alt_excerpt in duration_segment
    assert original_duration not in duration_segment


def test_VE_3_eliquis_unchanged_with_pen_record_present(
    client: Any, fixed_clock: Any
) -> None:
    """VE-3 (amended 2026-12-22): Eliquis unchanged. The full Eliquis
    acceptance suite passes with the pen record present. AC-5 and AC-8 are as
    amended (AC-8's test data keeps only the `field_entries` its records use).
    For GS-013, the test reads the row's `expected_product_ids` (it does not
    hard-code `ozempic-pen`), checks that they equal the expected results for
    the row's `input_name` and the response, and checks the pen's result and
    its freshness. `records[0]` is `eliquis-tablet` and `records[1]` is
    `ozempic-pen`; later products are appended after them.
    """
    data = _load_approved_data()
    assert len(data["records"]) >= 2
    assert data["records"][0]["product_id"] == "eliquis-tablet"
    assert data["records"][1]["product_id"] == "ozempic-pen"

    eliquis_record = data["records"][0]
    pen_record = data["records"][1]
    eliquis_effective_from, _ = _assert_date_preconditions(eliquis_record)
    _assert_date_preconditions(pen_record)
    fixed_clock.set(eliquis_effective_from)

    # Eliquis brand and generic lookups remain unchanged
    for query in ("ELIQUIS", "apixaban"):
        resp = client.get("/api/storage", params={"name": query})
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "found"
        _assert_version_labels_present(body)
        assert [r["product_id"] for r in body["results"]] == ["eliquis-tablet"]
        _assert_product_matches_record(body["results"][0], eliquis_record)
        assert body["results"][0]["freshness"]["status"] == "current"

    # Eliquis page omits all 3 after-first-use labels
    page_resp = client.get("/", params={"name": "Eliquis"})
    assert page_resp.status_code == 200
    visible = _parse_html(page_resp.text).visible_text
    for new_label in NEW_PAGE_LABELS:
        assert new_label not in visible

    # Verify Eliquis golden-set row GS-013 matches expected live results and
    # the live app at Eliquis current date without hard-coding product count
    with ELIQUIS_GOLDEN_SET_FILE.open(encoding="utf-8", newline="") as handle:
        gs_rows = {r["scenario_id"]: r for r in csv.DictReader(handle)}
    assert "GS-013" in gs_rows
    gs_013 = gs_rows["GS-013"]
    assert gs_013["verified_by"].strip() != ""
    assert gs_013["expected_status"] == "found"

    gs_013_expected_ids = [
        pid.strip()
        for pid in gs_013["expected_product_ids"].split(";")
        if pid.strip()
    ]
    live_expected_ids = _expected_product_ids_for_name(gs_013["input_name"], data)
    assert gs_013_expected_ids == live_expected_ids
    assert "ozempic-pen" in gs_013_expected_ids

    gs_resp = client.get("/api/storage", params={"name": gs_013["input_name"]})
    assert gs_resp.status_code == int(gs_013["expected_http_status"])
    gs_body = gs_resp.json()
    _assert_version_labels_present(gs_body)
    assert gs_body["status"] == gs_013["expected_status"]
    assert [r["product_id"] for r in gs_body["results"]] == gs_013_expected_ids
    pen_result = _find_result_by_product_id(gs_body["results"], "ozempic-pen")
    _assert_product_matches_record(pen_result, pen_record)
    assert pen_result["freshness"]["status"] == "current"
